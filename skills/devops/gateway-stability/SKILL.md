---
name: gateway-stability
description: "Diagnose and harden Hermes Gateway stability — service monitoring, auto-restart, watchdog cron, and platform-specific reconnect quirks."
version: 1.0.0
author: agent
license: MIT
tags: [gateway, stability, systemd, watchdog, cron, qq-bot]
metadata:
  hermes:
    category: devops
    tags: [gateway, stability, systemd, watchdog, cron, qq-bot]
---

# Gateway Stability & Hardening

Diagnose why Hermes Gateway appears to be "offline" or "dropping" and harden it against crashes, network blips, and platform-side disconnections.

**Triggers:** gateway down, offline, dropping, restarting, disconnected, QQ bot not responding, "掉线", WebSocket errors, platform adapter failures.

---

## Phase 1: Diagnosis

Always start here — don't jump to restarting. The gateway is usually fine and the user's perception of "offline" may be a platform-side reconnect cycle.

### 1.1 Check service status

```bash
hermes gateway status
```

Key things to look for:
- `Active: active (running)` — process is alive
- `✓ Systemd linger is enabled` — survives SSH logout
- Uptime — how long since last restart
- Recent journal lines — platform reconnects appear here

### 1.2 Check systemd service config

```bash
systemctl --user show hermes-gateway --property=Restart,RestartSec,RestartSteps,RestartMaxDelaySec
cat ~/.config/systemd/user/hermes-gateway.service
```

Healthy config should have:
```
Restart=always
RestartSec=5
RestartSteps=5
RestartMaxDelaySec=300
```

### 1.3 Inspect logs for reconnect patterns

```bash
# Recent gateway activity
tail -80 ~/.hermes/logs/gateway.log

# Errors and crashes
grep -i "error\|traceback\|crash\|fatal\|OOM" ~/.hermes/logs/gateway.log | tail -30

# Platform reconnect activity
grep -E "(Session resumed|WebSocket connected|WebSocket closed|Reconnecting)" ~/.hermes/logs/gateway.log | tail -20
```

### 1.4 Identify real vs. perceived issues

| Pattern | Meaning | Action |
|---------|---------|--------|
| `WebSocket closed: code=4009 reason=Session timed out` every ~30 min, immediately followed by `Reconnected` + `Session resumed` | **Normal** — QQ Bot protocol forces reconnect every 30 min. Gateway handles it in 2-3s. | ✅ No action needed |
| Repeated `WebSocket error: WebSocket closed` with no successful reconnect for >5 min | Real outage — QQ server-side or network problem | Restart gateway or wait for watchdog |
| No log activity at all | Process may be hung or crashed | Check `systemctl --user status hermes-gateway` |
| `OOM` or `Killed` in logs | Memory exhaustion | Check RSS in logs, consider Pi memory constraints |
| `Could not import tool module` | Missing Python dependency | Install via gateway venv pip (see Phase 3) |

**QQ Bot specific:** The QQ Bot platform (`wss://api.sgroup.qq.com/websocket`) enforces a ~30-minute WebSocket session. The server sends opcode 7 (reconnect request) with code 4009. The gateway adapter auto-reconnects with session resume (opcode 6). This is by design and NOT a bug. Messages arriving during the 2-3 second reconnection window may be lost — this is a QQ platform limitation.

---

## Phase 2: Hardening

### 2.1 systemd service tuning

The gateway is installed as a user systemd service. Ensure these settings:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Restart=always
RestartSec=5
RestartSteps=5
RestartMaxDelaySec=300
KillMode=mixed
TimeoutStopSec=210
```

- `Restart=always` — crash → auto-restart
- `RestartSec=5` — wait 5s before retry
- `RestartSteps=5` — after 5 rapid restarts, begin exponential backoff
- `RestartMaxDelaySec=300` — max backoff cap at 5 minutes
- `StartLimitIntervalSec=0` — never give up on restarting

Apply changes:
```bash
systemctl --user daemon-reload
systemctl --user restart hermes-gateway
```

### 2.2 Linger (survive SSH logout)

```bash
# Check
loginctl show-user $USER --property=Linger

# Enable if not set
sudo loginctl enable-linger $USER
```

### 2.3 Watchdog cron job

Create a lightweight health-check script at `~/.hermes/scripts/gateway-watchdog.sh` that:
1. Checks `systemctl --user is-active hermes-gateway` — restarts if dead
2. Greps gateway log for recent `Session resumed` or `WebSocket connected` — restarts if last successful connect >10 min ago
3. Exits silently (exit 0, no stdout) when healthy — no cron delivery noise

See `references/watchdog.sh` for the full script.

Register as a cron job:
```
cronjob tool:
  action: create
  name: "Gateway Watchdog"
  schedule: "every 5m"
  script: "gateway-watchdog.sh"
  no_agent: true
  deliver: local        # silent when healthy, alert on failure
```

### 2.4 Monitor memory

Gateway logs include periodic memory snapshots:
```
[MEMORY] rss=106MB gc=(1447, 10, 9) threads=6 uptime=54900s
```

On a Raspberry Pi (1GB RAM), RSS should stay under ~200MB. If it creeps up:
- Check for agent cache buildup (idle-TTL eviction runs automatically)
- Restart gateway periodically via cron if needed (e.g., daily at 4am)

---

## Phase 3: Common Fixes

### Missing Python modules in gateway venv

The gateway runs from `~/.hermes/hermes-agent/venv/`. If you see:
```
WARNING tools.registry: Could not import tool module tools.xxx: No module named 'yyy'
```

Install the missing module:
```bash
~/.hermes/hermes-agent/venv/bin/pip install yyy
```

Then restart gateway for it to take effect:
```bash
systemctl --user restart hermes-gateway
```

### Gateway crash loop

```bash
systemctl --user reset-failed hermes-gateway
systemctl --user restart hermes-gateway
```

### Dual user + system gateway services

```bash
hermes gateway status
# If it warns "Both user and system gateway services are installed":
sudo hermes gateway uninstall --system
```

### Gateway dies on WSL2 close

Requires `systemd=true` in `/etc/wsl.conf`. On Linux with systemd, linger is the fix.

---

## Pitfalls

- **"掉线" ≠ crash.** QQ Bot WebSocket reconnection every 30 minutes is protocol-mandated, not a bug. Don't chase this.
- **Watchdog must be silent when healthy.** Use `no_agent=true` + `deliver=local` + exit 0 with no stdout. Otherwise the user gets spammed every 5 minutes.
- **Script paths in cron must be relative.** Put scripts in `~/.hermes/scripts/` and reference by filename only.
- **`pip install` in gateway venv doesn't take effect until restart.** The running gateway process loaded modules at startup.
- **systemd `RestartSec` default is 100ms** — too fast. Always set it to at least 5s.
- **Don't use `WatchdogSec`** unless the process calls `sd_notify`. Hermes gateway doesn't — it would be killed as a false positive.
- **`hermes gateway restart` times out on slow hardware (Raspberry Pi).** The CLI's built-in timeout is shorter than the ~90s full restart cycle (stop + systemd pull-up + startup + QQ Bot reconnect). Always use `systemctl --user restart hermes-gateway` directly — give it a generous timeout (120s). The CLI wrapper is fine on fast x86 machines but fails on ARM SBCs.