"""Ежедневная загрузка: забирает из API данные за вчерашний день.

Запускается планировщиком каждый день в 7:00 (см. папку scheduler).
Если вчерашний день уже есть в базе — ничего не делает.
"""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from load_day import load_day
from log_setup import get_logger

log = get_logger("daily_load")

if __name__ == "__main__":
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    log.info("ежедневная загрузка за %s", yesterday)
    load_day(yesterday)
