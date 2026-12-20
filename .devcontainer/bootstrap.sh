#!/usr/bin/env bash
# Первичная настройка codespace: база, Metabase, дашборд.
# Заливка истории идёт в фоне — дашборд работает сразу и наполняется постепенно.
set -e
cd "$(dirname "$0")/.."

echo "=== bootstrap: python-зависимости ==="
pip install -q -r requirements.txt

echo "=== bootstrap: PostgreSQL ==="
if ! command -v psql > /dev/null 2>&1; then
  # В образе universal лежит сторонний репозиторий yarn с протухшим ключом —
  # из-за него apt-get update падает. Отключаем сторонние репы и ставим из основных.
  sudo mkdir -p /etc/apt/backup-sources
  sudo mv /etc/apt/sources.list.d/*.list /etc/apt/backup-sources/ 2>/dev/null || true
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql postgresql-contrib
fi
sudo service postgresql start
sleep 2
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='marketplace'" | grep -q 1 || \
  sudo -u postgres createdb marketplace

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
