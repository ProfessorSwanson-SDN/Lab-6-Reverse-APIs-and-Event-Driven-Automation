#!/usr/bin/env bash

BASE_URL="http://127.0.0.1:8000"
TOKEN="${WEBHOOK_TOKEN:-lab6-test-token}"

mkdir -p data logs

FAILED=0

echo "Lab 6 - Endpoint Test Results" > data/test_results.txt
date -u >> data/test_results.txt

test_endpoint() {
    local endpoint="$1"
    shift

    status=$(curl -sS \
        --max-time 180 \
        -o /tmp/lab6_response.json \
        -w "%{http_code}" \
        -X POST "$BASE_URL$endpoint" \
        -H "X-Webhook-Token: $TOKEN" \
        "$@") || status="000"

    if [ "$status" = "200" ]; then
        result="PASS"
    else
        result="FAIL"
        FAILED=1
    fi

    echo "$endpoint | HTTP $status | $result" \
        | tee -a data/test_results.txt
}

test_endpoint "/joke"

test_endpoint "/card/draw"

test_endpoint "/device/command" \
    -H "Content-Type: application/json" \
    -d '{"command":"show version"}'

test_endpoint "/restconf/system"

test_endpoint "/netconf/system"

if [ "$FAILED" -eq 0 ]; then
    echo "All five endpoint tests passed." \
        | tee -a data/test_results.txt
else
    echo "One or more endpoint tests failed." \
        | tee -a data/test_results.txt
    exit 1
fi