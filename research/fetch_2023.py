"""Загрузка продаж за 2023 год из API в pandas DataFrame.

Данные берём напрямую из API (тот же источник, что и в скриптах сбора),
так исследования не зависят от того, на каком этапе общая заливка в базу.
"""

import datetime as dt
import sys
import time

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("\\", 1)[0] + "\\src")

import pandas as pd
from api_client import fetch_day

YEAR = 2023


CACHE = __file__.rsplit("\\", 1)[0] + "\\sales_2023.pkl"


def load_year(year: int = YEAR) -> pd.DataFrame:
    """Возвращает DataFrame со всеми продажами за год.

    Если данные уже собирались (файл-кэш есть) — читаем с диска,
    повторно API не дёргаем."""
    import os
    if year == YEAR and os.path.exists(CACHE):
        print("Данные 2023 года берём из кэша:", CACHE)
        return pd.read_pickle(CACHE)

    frames = []
    start = dt.date(year, 1, 1)
    days = (dt.date(year, 12, 31) - start).days + 1

    for offset in range(days):
        day = start + dt.timedelta(days=offset)
        records = fetch_day(day.isoformat())
        if records:
            frames.append(pd.DataFrame(records))
        if offset % 50 == 0:
            print(f"{day}: собрано {len(frames)} дней с продажами")
        time.sleep(0.3)

    df = pd.concat(frames, ignore_index=True)

    # доводим данные до удобного вида
    # (в API встречаются пустые и некорректные значения — чистим)
    df["seconds"] = pd.to_numeric(
        df["purchase_time_as_seconds_from_midnight"], errors="coerce"
    ).fillna(0) % 86400
    df["purchase_time"] = pd.to_timedelta(df["seconds"], unit="s")
    df["purchase_datetime"] = pd.to_datetime(df["purchase_datetime"]) + df["purchase_time"]
    df["price_rub"] = df["price_per_item"] / 100
    df["discount_rub"] = df["discount_per_item"] / 100
    df["total_rub"] = df["total_price"] / 100
    df["month"] = df["purchase_datetime"].dt.to_period("M")

    return df.drop(columns=["seconds", "purchase_time"])


if __name__ == "__main__":
    df = load_year()
    df.to_pickle(__file__.rsplit("\\", 1)[0] + "\\sales_2023.pkl")
    print(f"Готово: {len(df)} строк, выручка {df.total_rub.sum():,.0f} руб.")
