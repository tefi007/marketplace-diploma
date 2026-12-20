"""Первичная загрузка: выкачивает всю доступную историю из API в базу.

Данные в API есть с 2022-01-01 и по вчерашний день. Скрипт идёт по дням
от старта до вчера, пропуская дни, которые уже есть в базе — так его
можно безопасно перезапускать.
"""

import datetime as dt
import sys
import time

sys.path.insert(0, __file__.rsplit("\\", 1)[0])

from db import get_connection
from load_day import load_day

HISTORY_START = dt.date(2022, 1, 1)  # раньше этой даты данных нет
PAUSE_SECONDS = 0.3                  # пауза между запросами, чтобы не долбить API


def days_already_loaded() -> set[dt.date]:
    """Дни, которые уже есть в базе (считаем по purchase_date)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT DISTINCT purchase_date FROM sales")
            return {row[0] for row in cursor.fetchall()}


def backfill() -> None:
    loaded = days_already_loaded()
    yesterday = dt.date.today() - dt.timedelta(days=1)
    total_days = (yesterday - HISTORY_START).days + 1
    done = 0

    for offset in range(total_days):
        day = HISTORY_START + dt.timedelta(days=offset)
        if day in loaded:
            continue
        load_day(day.isoformat())
        done += 1
        time.sleep(PAUSE_SECONDS)

    print(f"\nГотово. Добавлено дней: {done}. Всего дней в базе: "
          f"{len(days_already_loaded())}.")


if __name__ == "__main__":
    backfill()
