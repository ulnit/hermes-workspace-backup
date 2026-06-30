# Remote Chrome CDP Setup (agent-browser + SSH Tunnel)

Offload browser rendering to a more powerful LAN machine. The Hermes host
(typically resource-constrained, e.g. Raspberry Pi) sends CDP commands over
an SSH tunnel; Chrome runs headless on the remote box.

## Architecture

```
Hermes host (Pi)                 Remote machine (x86_64, lots of RAM)
┌─────────────────┐   SSH tunnel  ┌──────────────────────────────┐
│  agent-browser   │──────→───────│  Chrome headless CDP :9222   │
│  localhost:9223  │              │  systemd: chrome-cdp         │
│  AGENT_BROWSER_  │              │  Google Chrome stable        │
│  CDP_URL=http:// │              │  (not EPEL chromium)         │
│  localhost:9223  │              └──────────────────────────────┘
└─────────────────┘
```

## Remote Machine Setup (example: Rocky Linux 9)

### 1. Install Node.js

```bash
# Rocky/RHEL: NodeSource
curl -fsSL https://rpm.nodesource.com/setup_22.x | bash -
dnf install -y nodejs
# Verify: node --version && npm --version
```

### 2. Install Google Chrome (not EPEL chromium)

EPEL chromium on Rocky 9 has `libopenmpt.so.0: undefined symbol: mpg123_param2`.
Google Chrome stable works without issues.

```bash
curl -fsSL -o /tmp/chrome.rpm \
  https://dl.google.com/linux/direct/google-chrome-stable_current_x86_64.rpm
dnf install -y /tmp/chrome.rpm
# Clean up EPEL chromium if present: dnf remove -y chromium chromium-common
```

Pitfall: If the machine has a broken Docker CE repo (SSL errors), add
`--disablerepo=docker-ce-stable` to every `dnf` command.

### 3. Install agent-browser

```bash
npm install -g agent-browser
# Verify: npx agent-browser --version  # → 0.27.0+
```

### 4. Chrome CDP systemd service

```ini
# /etc/systemd/system/chrome-cdp.service
[Unit]
Description=Chrome Headless Remote Debugging (CDP)
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/google-chrome-stable \
  --headless \
  --disable-gpu \
  --no-sandbox \
  --disable-dev-shm-usage \
  --remote-debugging-port=9222 \
  --remote-debugging-address=0.0.0.0 \
  --disable-extensions \
  --disable-background-networking \
  --disable-sync \
  --no-first-run \
  --disable-default-apps \
  --hide-scrollbars \
  --metrics-recording-only \
  --mute-audio \
  --no-default-browser-check \
  --disable-features=TranslateUI,BlinkGenPropertyTrees \
  --window-size=1920,1080
Restart=always
RestartSec=5
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

Pitfall: `--remote-debugging-address=0.0.0.0` is sometimes ignored by headless
Chrome — the port may only bind to `127.0.0.1`. That's fine; we use SSH
tunneling anyway (more secure than exposing CDP — CDP has NO authentication).

```bash
systemctl daemon-reload
systemctl enable --now chrome-cdp
# Verify: curl -s http://localhost:9222/json/version
```

## Hermes Host Setup (Pi)

### 1. Install packages

```bash
apt-get install -y autossh sshpass
npm install -g agent-browser
```

### 2. SSH key auth

```bash
sshpass -p 'PASSWORD' ssh-copy-id root@REMOTE_IP
# Test: ssh root@REMOTE_IP 'echo ok'
```

### 3. autossh tunnel (user systemd service)

```ini
# ~/.config/systemd/user/autossh-cdp.service
[Unit]
Description=SSH Tunnel to Remote Chrome CDP (REMOTE:9222 → localhost:9223)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
Environment="AUTOSSH_GATETIME=0"
Environment="AUTOSSH_LOGFILE=%h/.hermes/logs/autossh-cdp.log"
Environment="AUTOSSH_PIDFILE=/tmp/autossh-cdp.pid"
ExecStart=/usr/bin/autossh -M 0 -N \
  -L 9223:127.0.0.1:9222 \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -o StrictHostKeyChecking=no \
  root@REMOTE_IP
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```

Pitfalls:
- User services use `WantedBy=default.target`, NOT `multi-user.target`.
- `-M 0` disables autossh's built-in monitoring port (simpler, fewer ports).
- Group error `status=216/GROUP` means the User= line is wrong or unneeded
  (user services already run as the owning user, omit User=).

```bash
systemctl --user daemon-reload
systemctl --user enable --now autossh-cdp
# Verify: ss -tlnp | grep 9223
# Verify: curl -s http://localhost:9223/json/version
```

### 4. Enable linger (survive logout)

```bash
loginctl enable-linger
```

Without linger, user systemd services die on logout. With linger, the
user session starts at boot and services persist.

### 5. Configure Hermes

Add to `~/.hermes/.env`:

```bash
AGENT_BROWSER_CDP_URL=http://localhost:9223
```

Browser toolset must be enabled: `hermes tools enable browser`, then
`/reset` (or restart gateway) to pick up the env var.

### 6. End-to-end test

```bash
AGENT_BROWSER_CDP_URL=http://localhost:9223 npx agent-browser navigate "https://www.baidu.com" --timeout 15
AGENT_BROWSER_CDP_URL=http://localhost:9223 npx agent-browser snapshot
```

## socat Alternative (NOT recommended)

Attempting `socat TCP-LISTEN:9222,fork,reuseaddr,bind=0.0.0.0 TCP:127.0.0.1:9222`
to expose CDP to the network failed with "Address already in use" even though
`ss` showed only 127.0.0.1:9222. Possible IPv6 binding conflict. SSH tunnel
is more reliable AND more secure.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| agent-browser timeout | Is `google.com` accessible from the remote machine? Try `baidu.com` or `httpbin.org` |
| CDP not responding | `curl http://localhost:9223/json/version` on Hermes host |
| Tunnel down | `systemctl --user status autossh-cdp` |
| Chrome dead | `ssh root@REMOTE 'systemctl status chrome-cdp'` |
| Port conflict | `ss -tlnp \| grep 922[23]` on both machines |