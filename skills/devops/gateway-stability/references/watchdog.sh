#!/bin/bash
# Gateway health watchdog — checks Hermes gateway is alive and QQ WebSocket is healthy.
# Runs as a cron job (no_agent=True). Silent when healthy, outputs alert when broken.
#
# INSTALL: Place in ~/.hermes/scripts/gateway-watchdog.sh, chmod +x,
# then register via cronjob tool with:
#   action: create, schedule: "every 5m", script: "gateway-watchdog.sh",
#   no_agent: true, deliver: local

set -euo pipefail

SERVICE="hermes-gateway"
LOG="${HERMES_HOME:-$HOME/.hermes}/logs/gateway.log"
NOW=$(date +%s)

# 1. Check systemd service is active
if ! systemctl --user is-active --quiet "$SERVICE"; then
    echo "❌ Gateway service is not active. Attempting restart..."
    systemctl --user restart "$SERVICE" 2>&1
    sleep 5
    if systemctl --user is-active --quiet "$SERVICE"; then
        echo "✅ Gateway restarted successfully."
    else
        echo "🚨 CRITICAL: Gateway failed to restart! Manual intervention required."
        echo "   Check: systemctl --user status $SERVICE"
        echo "   Logs:  journalctl --user -u $SERVICE -n 50"
    fi
    exit 0
fi

# 2. Check QQ WebSocket was recently healthy (within last 10 minutes)
# Look for "Session resumed" or "WebSocket connected" in gateway log
if [ -f "$LOG" ]; then
    # Get timestamp of last successful QQ connection
    LAST_OK=$(grep -E "(Session resumed|WebSocket connected)" "$LOG" | tail -1 | cut -d',' -f1)
    if [ -n "$LAST_OK" ]; then
        LAST_TS=$(date -d "${LAST_OK:0:19}" +%s 2>/dev/null || echo 0)
        AGE=$((NOW - LAST_TS))
        if [ $AGE -gt 600 ]; then
            echo "⚠️  QQ WebSocket has been disconnected for ${AGE}s (last OK: $LAST_OK)"
            echo "   Gateway process is running but QQ bot may be offline."
            echo "   Restarting gateway to force full reconnect..."
            systemctl --user restart "$SERVICE" 2>&1
            sleep 5
            if systemctl --user is-active --quiet "$SERVICE"; then
                echo "✅ Gateway restarted. Check logs to confirm QQ reconnected."
            fi
        fi
    fi
fi

# Healthy — silent exit (no output, no delivery)
exit 0