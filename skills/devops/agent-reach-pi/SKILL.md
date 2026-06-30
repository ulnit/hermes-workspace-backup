---
name: agent-reach-pi
description: Set up and configure Agent Reach channels on Raspberry Pi — OpenCLI, rdt-cli, xhs-cli, and workarounds for Pi's memory constraints.
triggers:
  - User wants to install or configure Agent Reach channels on Raspberry Pi
  - User mentions "小红书", "Reddit", "Agent Reach" + "Pi" or "树莓派"
  - OpenCLI commands time out on Pi
  - Chromium is too heavy for the device
---

# Agent Reach on Raspberry Pi

Agent Reach channels that depend on OpenCLI + Chromium will fail on Pi (905MB RAM) — Chromium consumes too much memory, causing all opencli commands to time out.

## Pi Memory Reality

- Pi has 905MB RAM, ~160MB used by Hermes gateway, ~200MB by desktop environment
- Chromium takes 200-300MB alone — system hits swap immediately
- `opencli daemon status` / `opencli xiaohongshu *` / `opencli reddit *` all time out when Chromium is running
- **Do NOT try to run Chromium + OpenCLI on Pi for agent-driven automation.** The user can open Chromium manually via VNC for one-time login, but agent automation needs lighter backends.

## Channel Strategy: Lightweight Alternatives

| Channel | Heavy Backend | Light Alternative | Auth Method |
|---------|--------------|-------------------|-------------|
| Reddit | OpenCLI | **rdt-cli** | `reddit_session` cookie |
| 小红书 | OpenCLI | **xhs-cli** or **xiaohongshu-mcp** | Cookie / QR scan |
| 雪球 | — | Cookie header | `xq_a_token` + `xq_r_token` |

### Reddit: rdt-cli

**pipx from git URL often fails on Pi** (GnuTLS error or timeout). Use the two-step workaround:

```bash
# Step 1: Clone locally (git clone works when pipx git fetch fails)
git clone --depth 1 https://github.com/public-clis/rdt-cli.git /tmp/rdt-cli

# Step 2: Install from local directory
pipx install --force /tmp/rdt-cli
```

If pipx is not installed:
```bash
pip install --break-system-packages pipx
```

Auth: export `reddit_session` cookie from browser → write to `~/.config/rdt-cli/credential.json`:
```json
{"cookies": {"reddit_session": "<VALUE>"}, "source": "manual", "username": "<USERNAME>", "modhash": null, "saved_at": 0, "last_verified_at": null}
```

Verify: `rdt status --json` → check `authenticated: true`

### 小红书: xhs-cli

**Heavy install — xhs-cli pulls camoufox, pycryptodome, lxml, numpy (~50+ deps).** On Pi, this takes 5-10 minutes. Use a mirror to speed up downloads:

```bash
# Option A: pipx with Tsinghua mirror (may still timeout on slow Pi)
PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple pipx install xiaohongshu-cli

# Option B: Manual venv (more control, survives pipx timeouts)
python3 -m venv ~/.local/share/xhs-cli-venv
~/.local/share/xhs-cli-venv/bin/pip install -i https://pypi.tuna.tsinghua.edu.cn/simple xiaohongshu-cli
ln -s ~/.local/share/xhs-cli-venv/bin/xhs ~/.local/bin/xhs
```

After install:
```bash
xhs login   # auto-extract from browser, or QR scan
```

## OpenCLI Extension Setup (for one-time browser login)

If the user MUST use OpenCLI for initial login, install the extension to a permanent location (NOT /tmp):

```bash
# Download extension
curl -sL -o /tmp/opencli-ext.zip \
  "https://github.com/jackwener/OpenCLI/releases/download/v1.8.5/opencli-extension-v1.0.20.zip"

# Extract to permanent location
mkdir -p ~/.config/opencli-ext
unzip -o /tmp/opencli-ext.zip -d ~/.config/opencli-ext/

# Symlink for convenience
ln -sf ~/.config/opencli-ext ~/opencli-ext
```

Then the user manually:
1. Opens Chromium → `chrome://extensions`
2. Enables Developer Mode
3. Clicks "Load unpacked" → selects `~/opencli-ext`
4. The extension connects to the daemon automatically

## OpenCLI Daemon Management

```bash
# Restart daemon
~/.hermes/node/bin/opencli daemon restart

# Check status (extension connection)
~/.hermes/node/bin/opencli daemon status
# Look for: "Extension: connected (v1.0.20)"

# Verify daemon is alive
curl -s http://localhost:19825/ping  # → {"ok":true}
```

Note: `opencli` may not be in PATH on Pi. Use full path: `~/.hermes/node/bin/opencli`.

## References

- `references/pi-memory-symptoms.md` — actual error transcripts and system state when Pi runs out of memory
- `references/pip-install-on-pi.md` — pip install workarounds: mirrors, manual venv, git clone patterns

## Pitfalls

### rdt-cli pipx install fails with GnuTLS error

`pipx install 'git+https://...'` may fail with `GnuTLS recv error (-110)` on Pi. Workaround: `git clone` the repo first, then `pipx install --force /path/to/cloned/repo`.

### xhs-cli install is very slow

xhs-cli has ~50 transitive dependencies including camoufox (headless browser), pycryptodome (C extension), lxml, and numpy. On Pi arm64, expect 5-10 minutes even with mirrors. Use background install (`terminal(background=true, notify_on_complete=true)`).

### Chromium + OpenCLI = timeout on Pi

Don't try to automate browser-based channels on Pi. All `opencli` commands time out when Chromium is running due to memory pressure. The user can manually log in via VNC, but agent-level automation must use lighter backends (rdt-cli, xhs-cli).

### Extension in /tmp gets cleaned

Never put the OpenCLI extension in /tmp — it gets cleaned on reboot. Use `~/.config/opencli-ext/` instead.

### Daemon loses connection after Chromium restart

After restarting Chromium, the extension service worker may not reconnect. Fix: `opencli daemon restart` then wait a few seconds.

### agent-reach doctor times out

When OpenCLI channels are configured but Chromium isn't running, `agent-reach doctor` will time out probing those channels. Kill Chromium first, then run doctor.

## Workflow: One-Time Login via VNC

1. Install OpenCLI + extension (permanent location)
2. User opens Chromium via VNC
3. User logs into xiaohongshu.com / reddit.com
4. Export cookies → configure lightweight backends (rdt-cli, xhs-cli)
5. Kill Chromium to free memory
6. Agent uses lightweight backends from then on