"""Исследование 2. Работа с клиентской базой и рост LTV (данные 2023 года).

Логика:
1. Разбиваем клиентов на сегменты: новые/вернувшиеся/постоянные,
   сколько покупок, какой средний чек.
2. Когортный анализ: как долго клиенты остаются активными,
   как выглядит повторные покупки по месяцам жизни клиента.
3. LTV: сколько денег приносит клиент за 3 / 6 / 12 месяцев
   с момента первой покупки — по когортам.
4. RFM-разметка: кого стимулировать (давно не покупали),
   кого беречь (топ по деньгам), куда направлять внимание.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fetch_2023 import load_year

OUT = str(Path(__file__).parent / "output") + "\\"
FIG_PARAMS = {"dpi": 150, "bbox_inches": "tight"}


def main() -> None:
    df = load_year()
    df["purchase_datetime"] = pd.to_datetime(df["purchase_datetime"])
    df["month"] = df["purchase_datetime"].dt.to_period("M")

    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.grid": True,
        "grid.alpha": 0.3,
    })

    # ---------- Базовые метрики клиентов ----------
    clients = df.groupby("client_id").agg(
        first=("month", "min"),
        last=("month", "max"),
        purchases=("purchase_datetime", "size"),
        revenue=("total_rub", "sum"),
        units=("quantity", "sum"),
    )
    clients["active_months"] = (
        clients["last"].astype(int) - clients["first"].astype(int) + 1
    )
    clients["revenue_per_month"] = clients["revenue"] / clients["active_months"]

    print("=== Клиентская база 2023 ===")
    print(f"Уникальных клиентов: {len(clients):,}")
    print(f"Среднее покупок на клиента: {clients['purchases'].mean():.1f}")
    print(f"Медиана выручки на клиента: {clients['revenue'].median():,.0f} руб.")
    print(f"Средняя выручка на клиента: {clients['revenue'].mean():,.0f} руб.")

    # ---------- Когорты по месяцу первой покупки ----------
    df = df.merge(clients["first"].rename("cohort"), on="client_id")
    cohort_size = clients.groupby("first")["revenue"].size()

    # retention: доля клиентов когорты, купивших в N-й месяц жизни
    activity = df.groupby(["cohort", "client_id"])["month"].apply(set)
    retention = []
    for cohort in cohort_size.index:
        buyers = activity.loc[cohort].index
        row = {"cohort": str(cohort), "clients": len(buyers)}
        life = df[df["cohort"] == cohort].copy()
        # порядковый номер месяца внутри жизни когорты:
        # от порядкового номера месяца покупки отнимаем номер когорты
        life["life_month"] = life["month"].astype(int) - cohort.ordinal
        for m in range(0, 6):
            active = life[life["life_month"] == m]["client_id"].nunique()
            row[f"m{m}"] = active / len(buyers)
        retention.append(row)
    ret = pd.DataFrame(retention)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for col in [f"m{i}" for i in range(6)]:
        ax.plot(ret["cohort"], ret[col] * 100, marker="o", label=f"месяц {col[1:]}")
    ax.set_title("Удержание клиентов по когортам: доля, купивших снова")
    ax.set_xlabel("Когорта (месяц первой покупки)")
    ax.set_ylabel("Доля клиентов, %")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.savefig(OUT + "retention.png", **FIG_PARAMS)

    # ---------- LTV когорт ----------
    ltv = df.groupby(["cohort", "month"]).agg(
        revenue=("total_rub", "sum"),
        clients=("client_id", "nunique"),
    ).reset_index()
    ltv["life_month"] = ltv["month"].astype(int) - ltv["cohort"].astype(int)
    ltv_cum = ltv.groupby(["cohort", "life_month"])["revenue"].sum()
    ltv_cum = ltv_cum.groupby(level=0).cumsum()
    ltv_cum = ltv_cum.reset_index(name="cum_revenue")
    ltv_cum["clients"] = ltv_cum["cohort"].map(cohort_size)
    ltv_cum["ltv"] = ltv_cum["cum_revenue"] / ltv_cum["clients"]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for cohort in cohort_size.index[:8]:
        line = ltv_cum[ltv_cum["cohort"] == cohort]
        ax.plot(line["life_month"], line["ltv"], marker="o", label=str(cohort))
    ax.set_title("LTV по когортам: накопленная выручка на клиента")
    ax.set_xlabel("Месяц жизни клиента")
    ax.set_ylabel("Накопленная выручка на клиента, руб.")
    ax.legend(title="Когорта", fontsize=9)
    fig.savefig(OUT + "ltv_cohorts.png", **FIG_PARAMS)

    # ---------- RFM ----------
    snapshot = df["purchase_datetime"].max()
    rfm = clients.copy()
    rfm["recency_days"] = (snapshot.to_period("M") - rfm["last"]).map(
        lambda x: x.n
    )
    quantiles = rfm[["recency_days", "purchases", "revenue"]].quantile(
        [0.25, 0.5, 0.75]
    )

    def r_score(days):
        return 4 if days <= quantiles.loc[0.25, "recency_days"] else \
               3 if days <= quantiles.loc[0.50, "recency_days"] else \
               2 if days <= quantiles.loc[0.75, "recency_days"] else 1

    def fm_score(value, column):
        q = quantiles[column]
        return 4 if value >= q.loc[0.75] else \
               3 if value >= q.loc[0.50] else \
               2 if value >= q.loc[0.25] else 1

    rfm["R"] = rfm["recency_days"].map(r_score)
    rfm["F"] = rfm["purchases"].map(lambda v: fm_score(v, "purchases"))
    rfm["M"] = rfm["revenue"].map(lambda v: fm_score(v, "revenue"))
    rfm["rfm"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)

    def segment(row) -> str:
        r, f, m = row["R"], row["F"], row["M"]
        if r >= 3 and f >= 3 and m >= 3:
            return "Чемпионы"
        if r >= 3 and f >= 3:
            return "Лояльные"
        if r >= 3 and m >= 3:
            return "Крупные, но редкие"
        if r <= 2 and f >= 3:
            return "Уходящие (покупали часто, давно нет)"
        if r <= 2 and m >= 3:
            return "Уходящие крупные"
        if f == 1:
            return "Одноразовые"
        return "Обычные"

    rfm["segment"] = rfm.apply(segment, axis=1)
    segments = rfm.groupby("segment").agg(
        clients=("revenue", "size"),
        revenue=("revenue", "sum"),
    ).sort_values("revenue", ascending=False)
    segments["revenue_share"] = segments["revenue"] / segments["revenue"].sum()

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh(segments.index[::-1], segments["revenue"][::-1] / 1e6,
            color="#2e86de")
    ax.set_title("RFM-сегменты: выручка, млн руб.")
    ax.set_xlabel("Выручка 2023, млн руб.")
    fig.savefig(OUT + "rfm_segments.png", **FIG_PARAMS)

    segments.to_csv(OUT + "rfm_segments.csv")
    rfm.reset_index().to_csv(OUT + "clients_rfm.csv", index=False)

    print("\n=== RFM-сегменты ===")
    print(segments.to_string(formatters={"revenue": "{:,.0f}".format,
                                         "revenue_share": "{:.1%}".format}))
    print(f"\nГрафики и таблицы сохранены в {OUT}")


if __name__ == "__main__":
    sys.exit(main())
