"""Автонастройка Metabase: админ, подключение базы, дашборд с карточками.

Идемпотентен: безопасно запускать повторно — существующие сущности
не дублируются. Используется при развёртывании (codespace/сервер):
Metabase должен уже работать на localhost:3000.
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE = os.getenv("METABASE_URL", "http://localhost:3000")
ADMIN_EMAIL = os.getenv("METABASE_ADMIN_EMAIL", "tefi@example.com")
ADMIN_PASSWORD = os.getenv("METABASE_ADMIN_PASSWORD", "Diploma2026!")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "marketplace"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

AVG_CHECK_SQL = """
SELECT avg(чек) FROM (
  SELECT sum(total_rub) AS чек
  FROM v_sales
  GROUP BY client_id, purchase_date
) покупки
""".strip()

MONTHLY_SQL = """
WITH месяцы AS (
  SELECT date_trunc('month', purchase_date) AS месяц,
         sum(total_rub) AS выручка
  FROM v_sales
  GROUP BY 1
)
SELECT месяц, выручка,
       avg(выручка) OVER (ORDER BY месяц
                          ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
         AS среднее_3_месяца
FROM месяцы
ORDER BY 1
""".strip()

CARDS = [
    {"name": "Выручка за всё время",
     "sql": "SELECT sum(total_rub) FROM v_sales",
     "display": "scalar", "w": 3},
    {"name": "Покупателей",
     "sql": "SELECT count(DISTINCT client_id) FROM v_sales",
     "display": "scalar", "w": 3},
    {"name": "Средний чек",
     "sql": AVG_CHECK_SQL,
     "display": "scalar", "w": 3},
    {"name": "Средняя скидка в цене, %",
     "sql": ("SELECT 100.0*sum(discount_rub*quantity)"
             "/sum(price_rub*quantity) FROM v_sales"),
     "display": "scalar", "w": 3},
    {"name": "Выручка по месяцам и скользящее среднее (3 мес.)",
     "sql": MONTHLY_SQL,
     "display": "line", "w": 12,
     "viz": {"graph.dimensions": ["месяц"],
             "graph.metrics": ["выручка", "среднее_3_месяца"]}},
    {"name": "Активность по часам дня",
     "sql": ("SELECT extract(hour FROM purchase_time) AS час, "
             "sum(total_rub) AS выручка FROM v_sales "
             "GROUP BY 1 ORDER BY 1"),
     "display": "bar", "w": 6,
     "viz": {"graph.dimensions": ["час"], "graph.metrics": ["выручка"]}},
    {"name": "Выручка по полу покупателей",
     "sql": ("SELECT gender AS пол, sum(total_rub) AS выручка "
             "FROM v_sales WHERE gender IS NOT NULL "
             "GROUP BY 1 ORDER BY 2 DESC"),
     "display": "pie", "w": 6},
    {"name": "Топ-10 товаров по выручке",
     "sql": ("SELECT product_id AS товар, sum(total_rub) AS выручка "
             "FROM v_sales GROUP BY 1 ORDER BY 2 DESC LIMIT 10"),
     "display": "bar", "w": 12,
     "viz": {"graph.dimensions": ["товар"], "graph.metrics": ["выручка"]}},
    {"name": "Антитоп-10 товаров (минимальная выручка)",
     "sql": ("SELECT product_id AS товар, sum(total_rub) AS выручка "
             "FROM v_sales GROUP BY 1 ORDER BY 2 ASC LIMIT 10"),
     "display": "bar", "w": 12,
     "viz": {"graph.dimensions": ["товар"], "graph.metrics": ["выручка"]}},
]


def call(method, path, payload=None, token=None):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json",
                 **({"X-Metabase-Session": token} if token else {})},
        method=method)
    return json.load(urllib.request.urlopen(req, timeout=120))


def wait_for_metabase(timeout=600):
    print("ждём запуска Metabase...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(BASE + "/api/health", timeout=5) as r:
                if json.load(r).get("status") == "ok":
                    print("Metabase работает")
                    return
        except Exception:
            pass
        time.sleep(5)
    raise RuntimeError("Metabase не поднялся за отведённое время")


def get_token():
    """Логин; если админа ещё нет — первичная регистрация через setup."""
    try:
        return call("POST", "/api/session",
                    {"username": ADMIN_EMAIL,
                     "password": ADMIN_PASSWORD})["id"]
    except urllib.error.HTTPError:
        props = call("GET", "/api/session/properties")
        if not props.get("setup-token"):
            raise
        call("POST", "/api/setup", {
            "token": props["setup-token"],
            "user": {"first_name": "Татьяна", "last_name": "Стефанова",
                     "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD,
                     "site_name": "Маркетплейс"},
            "prefs": {"site_name": "Маркетплейс", "site_locale": "ru"},
            "database": None, "invite": None,
        })
        print("администратор создан")
        return call("POST", "/api/session",
                    {"username": ADMIN_EMAIL,
                     "password": ADMIN_PASSWORD})["id"]


def main():
    wait_for_metabase()
    token = get_token()

    databases = call("GET", "/api/database", token=token)
    if isinstance(databases, dict):  # в новых версиях — {"data": [...]}
        databases = databases.get("data", [])
    db_id = next((d["id"] for d in databases
                  if d["name"] == "Маркетплейс"), None)
    if db_id is None:
        db_id = call("POST", "/api/database", {
            "engine": "postgres", "name": "Маркетплейс",
            "details": {**DB_CONFIG, "schema-filters-type": "all",
                        "ssl": False, "tunnel-enabled": False},
        }, token=token)["id"]
        print("база подключена, id:", db_id)
    else:
        print("база уже подключена, id:", db_id)

    dashboards = call("GET", "/api/dashboard", token=token)
    dash = next((d for d in dashboards
                 if d["name"] == "Маркетплейс: оперативные метрики"), None)
    if dash is None:
        dash = call("POST", "/api/dashboard",
                    {"name": "Маркетплейс: оперативные метрики"},
                    token=token)

    # карточки, уже лежащие на дашборде: name -> card_id
    existing = {}
    dash_detail = call("GET", f"/api/dashboard/{dash['id']}", token=token)
    for dc in dash_detail.get("dashcards", []):
        if dc.get("card_id"):
            c = call("GET", f"/api/card/{dc['card_id']}", token=token)
            existing[c["name"]] = c["id"]

    # старые названия, под которыми карточки могли быть созданы ранее
    RENAMED = {"Средняя сумма строки заказа": "Средний чек"}

    layout, col, row = [], 0, 0
    for spec in CARDS:
        card_id = existing.get(spec["name"])
        if card_id is None:  # первая версия дашборда могла использовать старое имя
            for old, new in RENAMED.items():
                if new == spec["name"] and old in existing:
                    card_id = existing.pop(old)
                    break
        payload = {
            "name": spec["name"],
            "dataset_query": {"type": "native", "database": db_id,
                              "native": {"query": spec["sql"]}},
            "display": spec["display"],
            "visualization_settings": spec.get("viz", {}),
        }
        if card_id is None:
            card_id = call("POST", "/api/card", payload, token=token)["id"]
            print("карточка создана:", spec["name"], card_id)
        else:
            call("PUT", f"/api/card/{card_id}", payload, token=token)
            print("карточка обновлена:", spec["name"], card_id)
        h = 4 if spec["display"] == "scalar" else 8
        layout.append({"id": card_id, "card_id": card_id,
                       "row": row, "col": col,
                       "size_x": spec["w"], "size_y": h})
        col += spec["w"]
        if col >= 12:
            col, row = 0, row + h
    call("PUT", f"/api/dashboard/{dash['id']}/cards",
         {"cards": layout}, token=token)
    print("дашборд собран, карточек:", len(layout))

    try:
        public = call("POST", f"/api/dashboard/{dash['id']}/public_link",
                      {}, token=token)
        print("публичная ссылка:", BASE + "/public/dashboard/" + public["uuid"])
    except urllib.error.HTTPError:
        print("публичная ссылка уже была создана ранее")

    print("настройка Metabase завершена")


if __name__ == "__main__":
    main()
