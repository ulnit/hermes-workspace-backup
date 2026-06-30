#!/bin/bash
# Gateway health watchdog — checks Hermes gateway is alive and QQ WebSocket is healthy.
# Runs as a cron job (no_agent=True). Silent when healthy, outputs alert when broken.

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

# 2. Check QQ WebSocket was recently healthy
# QQ protocol forces reconnect every 30 min — threshold must be >30 min (use 35 min = 2100s)
# Match: "Session resumed", "Ready", "WebSocket connected", "Reconnected"
THRESHOLD=2100  # 35 minutes — QQ session timeout is 30 min
if [ -f "$LOG" ]; then
    LAST_OK=$(grep -E "(Session resumed|WebSocket connected|Reconnected|QQBot.*Ready)" "$LOG" | tail -1 | cut -d',' -f1)
    if [ -n "$LAST_OK" ]; then
        LAST_TS=$(date -d "${LAST_OK:0:19}" +%s 2>/dev/null || echo 0)
        AGE=$((NOW - LAST_TS))
        if [ $AGE -gt $THRESHOLD ]; then
            # Skip if gateway was restarted in last 5 min — give QQ time to reconnect
            PROC_START=$(stat -c %Y /proc/$(systemctl --user show -p MainPID --value "$SERVICE")/cmdline 2>/dev/null || echo 0)
            if [ $((NOW - PROC_START)) -lt 300 ]; then
                exit 0
            fi
            echo "⚠️  QQ WebSocket has been disconnected for ${AGE}s (last OK: $LAST_OK)"
            echo "   Threshold: ${THRESHOLD}s (QQ session timeout is 30 min)"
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