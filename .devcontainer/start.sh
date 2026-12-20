#!/usr/bin/env bash
# Кодспейс засыпает и просыпается — этот скрипт поднимает сервисы после старта.
set -e
cd "$(dirname "$0")/.."

# После сна codespace перезапускаем сервисы вручную
sudo service postgresql start > /dev/null 2>&1 || true
if ! curl -s -m 3 http://localhost:3000/api/health > /dev/null 2>&1; then
  echo "=== start: поднимаем Metabase ==="
  nohup java -Xmx2g -jar .metabase/metabase.jar > .metabase/metabase.log 2>&1 &
fi

# если заливка истории ещё не доехала (свежий кодспейс) — докачать новые дни
python src/daily_load.py || true
