#!/usr/bin/env bash
# Кодспейс засыпает и просыпается — этот скрипт поднимает сервисы после старта.
set -e
cd "$(dirname "$0")/.."

# После сна codespace перезапускаем сервисы вручную
PGBIN=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | head -1)
if [ -d "$HOME/pgdata" ] && [ -n "$PGBIN" ]; then
  "$PGBIN/pg_ctl" -D "$HOME/pgdata" -l "$HOME/pg.log" -o "-p 5432 -k /tmp" start > /dev/null 2>&1 || true
else
  sudo -n service postgresql start > /dev/null 2>&1 || true
fi
if ! curl -s -m 3 http://localhost:3000/api/health > /dev/null 2>&1; then
  echo "=== start: поднимаем Metabase ==="
  nohup java -Xmx2g -jar .metabase/metabase.jar > .metabase/metabase.log 2>&1 &
fi

# если заливка истории ещё не доехала (свежий кодспейс) — докачать новые дни
python src/daily_load.py || true
