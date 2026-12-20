"""Загрузка продаж за один день из API в базу.

Используется и в ежедневном скрипте, и при первичной заливке истории.
Повторный запуск за тот же день безопасен: дубли отсекаются.
"""

import datetime as dt
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])

from api_client import fetch_day
from db import get_connection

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
        print(f"{date_str}: данных нет, пропускаем")
        return 0

    rows = []
    for record in records:
        # в данных встречаются пустые значения и значения за пределами суток
        raw_seconds = record.get("purchase_time_as_seconds_from_midnight") or 0
        seconds = raw_seconds % 86400
        rows.append((
            record["client_id"],
            record.get("gender"),
            day,
            dt.time(seconds // 3600, (seconds % 3600) // 60, seconds % 60),
            record["product_id"],
            record["quantity"],
            record["price_per_item"],
            record["discount_per_item"],
            int(record["total_price"]),
        ))

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(INSERT_SQL, rows)

    print(f"{date_str}: загружено {len(rows)} строк")
    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Использование: python load_day.py YYYY-MM-DD")
    load_day(sys.argv[1])
