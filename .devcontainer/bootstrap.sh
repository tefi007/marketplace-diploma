#!/usr/bin/env bash
# Первичная настройка codespace: база, Metabase, дашборд.
# Заливка истории идёт в фоне — дашборд работает сразу и наполняется постепенно.
set -e
cd "$(dirname "$0")/.."

echo "=== bootstrap: python-зависимости ==="
pip install -q -r requirements.txt

echo "=== bootstrap: схема базы ==="
python - <<'PY'
import sys; sys.path.insert(0, "src")
from db import ensure_database, get_connection
ensure_database()
conn = get_connection(); conn.autocommit = True
conn.cursor().execute(open("sql/schema.sql", encoding="utf-8").read())
conn.close()
print("схема готова")
PY

echo "=== bootstrap: заливка истории в фоне (займёт 30-60 минут) ==="
nohup python src/backfill.py > backfill.log 2>&1 &

echo "=== bootstrap: скачиваем Metabase ==="
mkdir -p .metabase
if [ ! -s .metabase/metabase.jar ]; then
  curl -sL -o .metabase/metabase.jar \
    https://downloads.metabase.com/latest/metabase.jar
fi

echo "=== bootstrap: запускаем Metabase ==="
nohup java -Xmx2g -jar .metabase/metabase.jar > .metabase/metabase.log 2>&1 &

echo "=== bootstrap: настройка Metabase (дашборд, карточки) ==="
python scripts/mb_bootstrap.py

echo "=== bootstrap готов ==="
