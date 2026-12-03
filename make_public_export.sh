#!/bin/zsh
# Build a clean copy for the public repo: no venv, no account IDs, no raw logs.
set -e
OUT=${1:-/tmp/coldgate_public}; rm -rf "$OUT"; mkdir -p "$OUT"
rsync -a --exclude .venv --exclude __pycache__ --exclude .pytest_cache --exclude 'infra/harness.json' --exclude 'results/*.log' --exclude 'results/smoke.jsonl' --exclude 'results/pilot*' ./ "$OUT/"
cd "$OUT"
if grep -rIn -E '[0-9]{12}|AKIA[0-9A-Z]{16}|aws_secret|data-go-kr' . | grep -v -E 'seo-|bus-|\.jsonl'; then echo "SENSITIVE MATCH"; exit 1; fi
grep -c -E '[0-9]{12}' results/*.jsonl || true
echo "export ready: $OUT"
