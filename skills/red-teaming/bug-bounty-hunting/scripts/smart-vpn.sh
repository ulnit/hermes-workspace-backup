#!/bin/bash
# smart-vpn.sh — On-demand VPN (only when blocked)
# Usage: smart-vpn start|stop|status|test <url>

VPN_CONFIG="${VPN_CONFIG:-/home/sean/ovpn/config/profile-autologin_jouyous.ovpn}"
VPN_PIDFILE="/tmp/smart-vpn.pid"
VPN_LOG="/tmp/smart-vpn.log"

vpn_start() {
  if [ -f "$VPN_PIDFILE" ] && kill -0 $(cat "$VPN_PIDFILE") 2>/dev/null; then
    echo "[VPN] Already running (PID $(cat $VPN_PIDFILE))"
    return 0
  fi
  echo "[VPN] Starting..."
  sudo openvpn --config "$VPN_CONFIG" --daemon --log "$VPN_LOG" --writepid "$VPN_PIDFILE" 2>&1
  sleep 5
  if ip addr show tun0 2>/dev/null | grep -q "inet "; then
    echo "[VPN] Connected: $(ip addr show tun0 | grep 'inet ' | awk '{print $2}')"
    return 0
  else
    echo "[VPN] Failed to connect"
    return 1
  fi
}

vpn_stop() {
  if [ -f "$VPN_PIDFILE" ]; then
    PID=$(cat "$VPN_PIDFILE")
    if kill -0 "$PID" 2>/dev/null; then
      echo "[VPN] Stopping (PID $PID)..."
      sudo kill "$PID" 2>/dev/null
      sleep 2
      echo "[VPN] Stopped"
    fi
    rm -f "$VPN_PIDFILE"
  else
    echo "[VPN] Not running"
  fi
}

vpn_status() {
  if [ -f "$VPN_PIDFILE" ] && kill -0 $(cat "$VPN_PIDFILE") 2>/dev/null; then
    echo "[VPN] Running (PID $(cat $VPN_PIDFILE))"
    ip addr show tun0 2>/dev/null | grep "inet " || echo "  No tun0 IP"
  else
    echo "[VPN] Not running"
  fi
}

# Check if a URL is blocked (times out or returns 000)
is_blocked() {
  local url="$1"
  local timeout="${2:-5}"
  local code
  code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout "$timeout" --max-time "$((timeout + 3))" "$url" 2>/dev/null)
  if [ "$code" = "000" ]; then
    return 0  # blocked
  fi
  return 1  # accessible
}

# Try direct, fall back to VPN
try_with_vpn_fallback() {
  local url="$1"
  local timeout="${2:-5}"

  echo "[*] Trying direct: $url"
  if ! is_blocked "$url" "$timeout"; then
    echo "  ✓ Direct OK"
    return 0
  fi

  echo "  ✗ Blocked — starting VPN..."
  vpn_start || return 1

  echo "[*] Retrying via VPN: $url"
  sleep 2
  if ! is_blocked "$url" "$timeout"; then
    echo "  ✓ VPN OK"
    return 0
  else
    echo "  ✗ Still blocked even with VPN"
    return 1
  fi
}

case "${1:-}" in
  start)  vpn_start ;;
  stop)   vpn_stop ;;
  status) vpn_status ;;
  test)
    try_with_vpn_fallback "${2:-https://github.com}" "${3:-5}"
    ;;
  *)
    echo "Usage: smart-vpn.sh {start|stop|status|test <url>}"
    echo ""
    echo "  start     — Start VPN (if not already running)"
    echo "  stop      — Stop VPN"
    echo "  status    — Check VPN status"
    echo "  test URL  — Try direct, fall back to VPN if blocked"
    ;;
esac