# Infrastructure Health Check & Watchdog Patterns

Quick diagnostic checklist and automated monitoring for the bug bounty toolchain.

## Gateway Watchdog (Hermes Agent)

If the Hermes Agent Gateway keeps the QQ/Discord/Telegram bot alive, set up a health-check cron job:

```bash
# Script: ~/.hermes/scripts/gateway-watchdog.sh
# Checks: (1) systemd service active, (2) platform WebSocket recently healthy
# Auto-restarts if broken. Silent when healthy.

# Cron job (created via Hermes cronjob tool):
# Action: create, Schedule: every 5m, no_agent=true, deliver=local
```

Key signals in gateway logs:
- `WebSocket closed: code=4009 reason=Session timed out` — QQ platform enforces reconnect every ~30 min. NORMAL if followed by `Reconnected` + `Session resumed`.
- Prolonged failure (5+ reconnect attempts without success) — trigger a full gateway restart.

## Network Diagnostic Checklist

When scans return empty or targets are unreachable:

### Step 1: Is the network UP?
```bash
ping -c 1 -W 2 8.8.8.8          # ICMP should work even when HTTPS is blocked
ping -c 1 -W 2 192.168.1.1       # LAN gateway
```

### Step 2: Does DNS resolve?
```bash
getent hosts google.com          # Should return IPs
getent hosts <target>.com        # Verify target resolves
```

### Step 3: Can we reach HTTPS?
```bash
curl -sk -o /dev/null -w '%{http_code}' --connect-timeout 5 https://www.baidu.com
# If this works but google.com returns 000 → GFW / selective blocking (common in China).
# The network IS working — only specific foreign IP ranges are filtered.
# Use a VPN or route through a non-blocked machine.

curl -sk -o /dev/null -w '%{http_code}' --connect-timeout 5 https://www.google.com
# 000 = TCP connection dropped (firewall/proxy blocking port 443)
# 200 = OK
```

**Critical pattern: some HTTPS sites work, others don't**
This is the GFW / selective-filtering pattern. If `baidu.com` returns 200 but `google.com` returns 000, outbound HTTPS is NOT globally blocked — only specific IP ranges are filtered. The network is functional for Chinese and many non-Google foreign sites. Test with multiple foreign targets before assuming all HTTPS is broken.

**Critical pattern: DNS works but HTTPS returns 000 on ALL sites**
This means outbound TCP port 443 is being globally dropped by a firewall/proxy.

### Step 4: Is the VPN needed?
```bash
bash ~/bbtools/smart-vpn.sh status    # Check if VPN is running
bash ~/bbtools/smart-vpn.sh start     # Connect if needed
# Re-test with: curl -sk --connect-timeout 5 https://<target>.com
```

## Remote Machine Connectivity

The bug bounty pipeline relies on a remote LAN machine (192.168.1.12) for:
- Heavy browser automation (Chrome CDP on port 9222 → Pi tunnel on 9223)
- Running scans from a less-restricted network

### SSH Key Auth Troubleshooting
```bash
# Test connectivity
ssh -o ConnectTimeout=5 -o BatchMode=yes 192.168.1.12 'echo OK'

# If "Permission denied (publickey)":
# 1. Check local key exists: ls ~/.ssh/id_rsa
# 2. Re-push key to remote: ssh-copy-id sean@192.168.1.12
# 3. Verify key in remote authorized_keys
```

### Browser Tunnel Check
```bash
# Check autossh tunnel
systemctl --user status autossh-chrome-cdp-tunnel

# Test CDP endpoint
curl -s http://localhost:9223/json | head -5
# Should return JSON array of pages
```

## Credential Expiration Patterns

Bug bounty platforms require manual re-authentication periodically. Track these:

| Platform | Auth Method | Expiry Signal | Renewal |
|----------|------------|---------------|---------|
| HackerOne API | HTTP Basic Auth (username + token) | 401 on any endpoint | Generate new token at hackerone.com/settings/api_token |
| Bugcrowd | Cookie pair (_bugcrowd_session + _crowdcontrol_session_key) | 401 on /submissions.json or /engagements.json | User logs in via browser, copies cookies from DevTools |
| GitHub | PAT in ~/.git-credentials | Rate limit hits 0 or 401 | Generate new token at github.com/settings/tokens |

**When cookie-based auth breaks**: the `_bugcrowd_session` JWT can be base64-decoded to check the embedded `iat` (issued-at) timestamp. Sessions typically last hours, not days.

**Stored credential drift**: credentials saved in `.env`, `.git-credentials`, or `bc_cookies.txt` can silently become stale placeholders. Always verify with a test API call:
```bash
# H1: curl -u "user:token" https://api.hackerone.com/v1/hackers/reports → 200 = valid
# BC: curl -b "cookies" https://bugcrowd.com/submissions.json → 200 = valid
# GH: curl -H "Authorization: token X" https://api.github.com/rate_limit → 200 = valid
```
A `***` placeholder or truncated 13-char value means the credential was never properly stored — needs fresh input.

## Cloudflare Rate-Limit Detection

When Cloudflare/Castle rate-limits the Pi's IP, HTTP 429 is returned with an HTML error page:

```
HTTP/2 429
Content-Type: text/html
Reference ID: CF-87d27f8
Message: "Not Allowed — We've detected some abnormal traffic"
```

**Check**: same Reference ID across multiple requests = same rate-limit bucket. VPN can help if the VPN IP range isn't also flagged. If VPN also returns 429, the VPN server's IP range is in the same blocked pool — try a different VPN endpoint.

## Hermes Gateway Tool Dependencies

The Hermes gateway logs warnings when Python modules are missing:
```
WARNING tools.registry: Could not import tool module tools.browser_dialog_tool: No module named 'websockets'
```

Fix: install the missing module in the gateway venv:
```bash
~/.hermes/hermes-agent/venv/bin/pip install websockets
```
Gateway restart required for the new module to take effect.

## Daily Scan Pipeline

The `scripts/daily-bb-scan.sh` in the bug-bounty-hunting skill runs a lightweight daily scan across top bounty targets. It's designed to be scheduled as a Hermes cron job:

```
cronjob create "every day at 6am" \
  --script daily-bb-scan.sh \
  --no_agent \
  --deliver local
```

The script does NOT replace full deep-dive recon sessions — it's an early-warning system that alerts when a target's posture changes (new open ports, newly exposed endpoints).