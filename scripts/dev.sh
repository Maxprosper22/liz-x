#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p data

if ! curl -sf -o /dev/null --max-time 1 http://127.0.0.1:8090/api/health; then
  uv run liz-x >>/tmp/lizx-api.log 2>&1 &
fi

i=0
while [ "$i" -lt 40 ]; do
  if curl -sf -o /dev/null --max-time 1 http://127.0.0.1:8090/api/health; then
    break
  fi
  i=$((i + 1))
  sleep 0.5
done

cd "$ROOT/fe"
if ! curl -sf -o /dev/null --max-time 1 http://127.0.0.1:8080/; then
  npm run dev >>/tmp/lizx-fe.log 2>&1 &
fi
