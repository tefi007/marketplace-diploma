"""Ежедневная загрузка: забирает из API данные за вчерашний день.

Запускается планировщиком каждый день в 7:00 (см. папку scheduler).
Если вчерашний день уже есть в базе — ничего не делает.
"""

import datetime as dt
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])

from load_day import load_day

if __name__ == "__main__":
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    print(f"Ежедневная загрузка за {yesterday}")
    load_day(yesterday)
