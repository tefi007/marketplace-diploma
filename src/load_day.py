"""Загрузка продаж за один день из API в базу.

Используется и в ежедневном скрипте, и при первичной заливке истории.
Повторный запуск за тот же день безопасен: дубли отсекаются.
"""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from api_client import fetch_day
from db import get_connection
from log_setup import get_logger

log = get_logger("load_day")

INSERT_SQL = """
    INSERT INTO sales
        (client_id, gender, purchase_date, purchase_time,
         product_id, quantity, price_kop, discount_kop, total_kop)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT DO NOTHING;
"""


def load_day(date_str: str) -> int:
    """Скачивает день date_str ('yyyy-mm-dd') и пишет в sales.
    Возвращает число вставленных строк."""
    day = dt.date.fromisoformat(date_str)
    records = fetch_day(date_str)
    if not records:
        log.info("%s: данных нет, пропускаем", date_str)
        return 0

    rows = []
    skipped = 0
    for record in records:
        try:
            # в данных встречаются пустые значения и значения
            # за пределами суток — приводим всё к безопасному виду
            raw_seconds = record.get("purchase_time_as_seconds_from_midnight") or 0
            seconds = raw_seconds % 86400
            rows.append((
                int(record["client_id"]),
                record.get("gender"),
                day,
                dt.time(seconds // 3600, (seconds % 3600) // 60, seconds % 60),
                int(record["product_id"]),
                int(record["quantity"]),
                int(record["price_per_item"]),
                int(record["discount_per_item"]),
                int(record["total_price"]),
            ))
        except (TypeError, ValueError, KeyError):
            # битые строки пропускаем, но считаем их
            skipped += 1

    if skipped:
        log.warning("%s: пропущено битых строк: %d", date_str, skipped)

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(INSERT_SQL, rows)

    log.info("%s: загружено %d строк", date_str, len(rows))
    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Использование: python load_day.py YYYY-MM-DD")
    load_day(sys.argv[1])
