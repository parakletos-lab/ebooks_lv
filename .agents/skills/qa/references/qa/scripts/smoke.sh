#!/usr/bin/env bash
set -euo pipefail

base_url="http://127.0.0.1:${QA_PORT:-8083}"
curl -fsS --max-time 10 "$base_url/healthz" >/dev/null

html=$(curl -fsSL --max-time 10 "$base_url/")
for marker in 'data-eblv-mozello-theme="1"' 'mozello_theme.css'; do
  if [[ "$html" != *"$marker"* ]]; then
    printf '[smoke] Missing catalog marker %s\n' "$marker" >&2
    exit 1
  fi
done

for path in /catalog/free-books /book/3 /book/5 /app_static/css/mozello_theme.css /app_static/icons/logo.svg /app_static/icons/cart.svg; do
  status=$(curl -sS --max-time 10 --output /dev/null --write-out '%{http_code}' "$base_url$path")
  if [[ "$status" != 200 ]]; then
    printf '[smoke] GET %s returned %s, expected 200\n' "$path" "$status" >&2
    exit 1
  fi
  printf '[smoke] GET %s passed\n' "$path"
done
