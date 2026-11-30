#!/usr/bin/env sh
set -eu

API_URL="${API_URL:-http://localhost:8000}"
WEB_URL="${WEB_URL:-http://localhost:3000}"

echo "Checking API health at ${API_URL}/health ..."
health="$(curl -fsS "${API_URL}/health")"
echo "$health" | grep -q '"api":"ok"'
echo "$health" | grep -q '"mysql":"ok"'
echo "$health" | grep -q '"redis":"ok"'
echo "$health" | grep -q '"status":"ok"'

echo "Checking web at ${WEB_URL} ..."
curl -fsS "${WEB_URL}" | grep -qi "SOHOZ"

echo "Smoke OK"
