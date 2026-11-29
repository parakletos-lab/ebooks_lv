#!/usr/bin/env bash
set -euo pipefail
qa_dir=$(cd "$(dirname "$0")/.." && pwd)
cd "$(git -C "$qa_dir" rev-parse --show-toplevel)"

compose=(docker compose --project-directory "$PWD" --project-name ebookslv-qa -f "$qa_dir/compose.yml")
scripts=/app/.agents/skills/qa/references/qa/scripts

case "${1:-start}" in
  start|reset) ;;
  stop) exec "${compose[@]}" down ;;
  compose) shift; exec "${compose[@]}" "$@" ;;
  *) echo "Usage: $0 [start | reset | stop | compose <args>]" >&2; exit 2 ;;
esac

if [[ ! -f calibre-web/requirements.txt ]]; then
  echo "Initialize Calibre-Web with git submodule update --init --recursive." >&2
  exit 1
fi

"${compose[@]}" --profile build build calibre-web
if [[ "${1:-start}" == reset ]]; then
  "${compose[@]}" down --volumes
else
  "${compose[@]}" stop calibre-web
fi

git archive HEAD library | "${compose[@]}" run --rm --no-deps -T --user root calibre-web sh -euc '
  if [ -s /app/library/metadata.db ]; then
    cat >/dev/null
    exit
  fi
  fixture=$(mktemp -d)
  tar -xf - -C "$fixture" --exclude=library/.DS_Store
  test -s "$fixture/library/metadata.db"
  chown -R appuser:appuser "$fixture/library" /app/config
  chown appuser:appuser /app/library
  for entry in "$fixture"/library/*; do
    [ "$entry" = "$fixture/library/metadata.db" ] || cp -a "$entry" /app/library/
  done
  cp -a "$fixture/library/metadata.db" /app/library/metadata.db.tmp
  mv /app/library/metadata.db.tmp /app/library/metadata.db
'
"${compose[@]}" run --rm --no-deps -T calibre-web sh -euc '
  cd "$1"
  python bootstrap_settings.py
  python bootstrap_admin.py
  python bootstrap_non_admin_user.py
  python bootstrap_price_for_sample_book.py
  python bootstrap_mz_pictures_for_sample_book.py
  python bootstrap_order_for_non_admin.py
' qa "$scripts"

if ! "${compose[@]}" up -d --wait --wait-timeout 90; then
  "${compose[@]}" logs --tail 60
  exit 1
fi
bash "$qa_dir/scripts/smoke.sh"
printf '[qa] Ready at http://127.0.0.1:%s/ (accounts in %s)\n' "${QA_PORT:-8083}" "$qa_dir/credentials.env"
