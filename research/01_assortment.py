"""Исследование 1. Оптимизация ассортиментной матрицы (данные 2023 года).

Логика:
1. ABC-анализ по выручке: какая доля выручки даётся какой группой товаров.
2. XYZ-анализ по стабильности продаж месяц к месяцу (коэффициент вариации).
3. Скидочная нагрузка: где скидки съедают маржу, а где их нет вообще.
4. Итоговая матрица ABC-XYZ с конкретными предложениями по каждой ячейке.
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


def abc_group(share_cum: float) -> str:
    if share_cum <= 0.80:
        return "A"
    if share_cum <= 0.95:
        return "B"
    return "C"


def xyz_group(cv: float) -> str:
    if cv <= 0.5:
        return "X"
    if cv <= 1.0:
        return "Y"
    return "Z"


def main() -> None:
    df = load_year()

    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.grid": True,
        "grid.alpha": 0.3,
    })

    # ---------- ABC по выручке ----------
    product = df.groupby("product_id").agg(
        revenue=("total_rub", "sum"),
        units=("quantity", "sum"),
        orders=("client_id", "size"),
    ).sort_values("revenue", ascending=False)
    product["share"] = product["revenue"] / product["revenue"].sum()
    product["share_cum"] = product["share"].cumsum()
    product["abc"] = product["share_cum"].map(abc_group)

    abc_stats = product.groupby("abc").agg(
        products=("revenue", "size"),
        revenue=("revenue", "sum"),
    )
    abc_stats["share"] = abc_stats["revenue"] / product["revenue"].sum()

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(abc_stats.index, abc_stats["share"] * 100,
           color=["#2e86de", "#54a0ff", "#c8d6e5"])
    for i, (name, row) in enumerate(abc_stats.iterrows()):
        ax.text(i, row["share"] * 100 + 1,
                f'{row["share"]*100:.1f}%\n({int(row["products"]):,} товаров)',
                ha="center")
    ax.set_title("ABC-анализ: доля выручки по группам товаров")
    ax.set_xlabel("Группа")
    ax.set_ylabel("Доля выручки, %")
    ax.set_ylim(0, 100)
    fig.savefig(OUT + "abc_share.png", **FIG_PARAMS)

    # ---------- XYZ по стабильности ----------
    monthly = df.pivot_table(index="product_id", columns="month",
                             values="total_rub", aggfunc="sum", fill_value=0)
    cv = monthly.std(axis=1) / monthly.mean(axis=1).replace(0, np.nan)
    product["cv"] = cv
    product["xyz"] = product["cv"].map(xyz_group)

    xyz_stats = product.groupby("xyz")["revenue"].agg(["size", "sum"])
    xyz_stats.columns = ["products", "revenue"]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(xyz_stats.index, xyz_stats["products"],
           color=["#10ac84", "#ff9f43", "#ee5253"])
    for i, (name, row) in enumerate(xyz_stats.iterrows()):
        ax.text(i, row["products"] + 150, f'{row["products"]:,}', ha="center")
    ax.set_title("XYZ-анализ: число товаров по стабильности спроса")
    ax.set_xlabel("Группа (X — стабильный спрос, Z — скачущий)")
    ax.set_ylabel("Число товаров")
    fig.savefig(OUT + "xyz_counts.png", **FIG_PARAMS)

    # ---------- Скидки ----------
    df["list_revenue"] = df["quantity"] * df["price_rub"]
    disc = df.groupby("product_id").agg(
        revenue=("total_rub", "sum"),
        list_revenue=("list_revenue", "sum"),
    )
    disc["discount_share"] = 1 - disc["revenue"] / disc["list_revenue"]
    product = product.join(disc[["discount_share"]])

    top_discount = product.sort_values("discount_share", ascending=False).head(15)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(range(len(top_discount)),
            top_discount["discount_share"] * 100, color="#ee5253")
    ax.set_yticks(range(len(top_discount)))
    ax.set_yticklabels([f"Товар {i}" for i in top_discount.index])
    ax.invert_yaxis()
    ax.set_title("15 товаров с самой большой скидочной нагрузкой")
    ax.set_xlabel("Доля скидки в цене, %")
    fig.savefig(OUT + "top_discounts.png", **FIG_PARAMS)

    # ---------- Итоговая матрица ----------
    matrix = product.groupby(["abc", "xyz"]).agg(
        products=("revenue", "size"),
        revenue=("revenue", "sum"),
        avg_discount=("discount_share", "mean"),
    ).reset_index()
    matrix["revenue_share"] = matrix["revenue"] / product["revenue"].sum()

    product.reset_index().to_csv(OUT + "product_matrix.csv", index=False)
    matrix.to_csv(OUT + "abc_xyz_matrix.csv", index=False)

    print("=== Итоговая матрица ABC-XYZ ===")
    print(matrix.to_string(index=False,
                           formatters={"revenue": "{:,.0f}".format,
                                       "avg_discount": "{:.1%}".format,
                                       "revenue_share": "{:.1%}".format}))
    print(f"\nВсего товаров: {len(product):,}")
    print(f"Выручка 2023: {product['revenue'].sum():,.0f} руб.")
    print(f"Графики и таблицы сохранены в {OUT}")


if __name__ == "__main__":
    sys.exit(main())
