#!/bin/bash

# Verification script for Docker infrastructure
# Tests acceptance criteria for issue 001-docker-foundation

set -e

echo "=== Docker Infrastructure Verification ==="
echo ""

FAILED=0
PASSED=0

# Test 1: Docker Compose starts both services without errors
echo "[TEST 1] Checking docker compose up..."
if docker compose up -d 2>&1 | grep -q "error\|Error\|ERROR"; then
    echo "  ❌ FAILED: docker compose up had errors"
    FAILED=$((FAILED + 1))
else
    echo "  ✅ PASSED: docker compose up succeeded"
    PASSED=$((PASSED + 1))
fi

# Give services time to start
sleep 5

# Test 2: Vue app is served at localhost:5173
echo "[TEST 2] Checking http://localhost:5173..."
if curl -s -o /dev/null -w "%{http_code}" http://localhost:5173 | grep -q "200"; then
    echo "  ✅ PASSED: Vue app is served at localhost:5173"
    PASSED=$((PASSED + 1))
else
    echo "  ❌ FAILED: Vue app not responding at localhost:5173"
    FAILED=$((FAILED + 1))
fi

# Test 3: API health endpoint returns 200 OK
echo "[TEST 3] Checking /api/health endpoint..."
if curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/health | grep -q "200"; then
    echo "  ✅ PASSED: /api/health returns 200 OK"
    PASSED=$((PASSED + 1))
else
    echo "  ❌ FAILED: /api/health not returning 200 OK"
    FAILED=$((FAILED + 1))
fi

# Test 4: UI displays "Connected" status
echo "[TEST 4] Checking UI displays 'Connected'..."
if curl -s http://localhost:5173 | grep -qi "connected"; then
    echo "  ✅ PASSED: UI displays 'Connected' status"
    PASSED=$((PASSED + 1))
else
    echo "  ❌ FAILED: UI does not display 'Connected' status"
    FAILED=$((FAILED + 1))
fi

# Cleanup
docker compose down

echo ""
echo "=== Results ==="
echo "PASSED: $PASSED"
echo "FAILED: $FAILED"

if [ $FAILED -eq 0 ]; then
    echo "✅ All tests passed!"
    exit 0
else
    echo "❌ Some tests failed"
    exit 1
fi
