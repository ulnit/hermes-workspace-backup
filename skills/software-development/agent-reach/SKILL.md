---
name: agent-reach
description: Install and configure Agent Reach — internet access toolkit for AI agents (web, YouTube, GitHub, RSS, social media channels).
version: 1.0.0
triggers:
  - User asks to install Agent Reach
  - User wants to configure Agent Reach channels (Twitter, Reddit, XHS, etc.)
  - agent-reach doctor shows broken channels
  - User mentions "agent-reach install"
---

# Agent Reach

Agent Reach is an internet access toolkit for AI agents. It installs upstream CLI tools (OpenCLI, twitter-cli, bili-cli, rdt-cli, yt-dlp, mcporter, gh CLI, etc.) and provides a unified selector, installer, health checker and router.

Docs: https://github.com/Panniantong/agent-reach

## Quick Install

```bash
# Preferred: pipx (if available)
pipx install https://github.com/Panniantong/agent-reach/archive/main.zip
agent-reach install --env=auto

# Fallback: venv (when pipx not available, e.g. Pi without sudo)
python3 -m venv ~/.agent-reach-venv
source ~/.agent-reach-venv/bin/activate
pip install https://github.com/Panniantong/agent-reach/archive/main.zip
agent-reach install --env=auto
```

## Pitfalls & Workarounds

### Pi / Slow Network: pip install from GitHub times out

**Problem:** `pip install https://github.com/.../main.zip` times out on Raspberry Pi or slow networks.

**Fix:** Download the zip first with curl, then install locally:

```bash
curl -sL --connect-timeout 30 --max-time 120 -o /tmp/agent-reach-main.zip \
  https://github.com/Panniantong/agent-reach/archive/main.zip
source ~/.agent-reach-venv/bin/activate
pip install /tmp/agent-reach-main.zip
```

### Build dependency timeout (hatchling)

**Problem:** `pip install` hangs on "Installing build dependencies" because hatchling download is slow.

**Fix:** Install hatchling separately first, then use `--no-build-isolation`:

```bash
source ~/.agent-reach-venv/bin/activate
pip install hatchling
pip install --no-build-isolation --no-deps /tmp/agent-reach-main.zip
# Then install runtime deps
pip install feedparser loguru python-dotenv pyyaml requests rich yt-dlp
```

### mcporter npm install timeout

**Problem:** `npm install -g mcporter` times out on first attempt.

**Fix:** Retry with longer timeout. npm is slow on Pi but usually succeeds on second attempt.

### yt-dlp first-run timeout

**Problem:** `agent-reach doctor` reports yt-dlp timeout (>10s) on first run.

**Fix:** This is a one-time issue. yt-dlp works fine on subsequent runs. Run `timeout 30 yt-dlp --version` to warm it up.

### V2EX blocked in China

**Problem:** V2EX API connection fails with timeout (GFW).

**Fix:** V2EX requires VPN or proxy. Use smart-vpn skill to connect before accessing V2EX.

### agent-reach doctor hangs on OpenCLI channels

**Problem:** `agent-reach doctor` times out (>30s) when OpenCLI daemon is running but Chromium is not open.

**Cause:** The doctor probes OpenCLI channels by running `opencli xiaohongshu whoami` etc., which try to open a browser tab. Without Chromium running, these commands hang.

**Fix:** Either start Chromium before running `agent-reach doctor`, or kill the OpenCLI daemon temporarily (`pkill -f "opencli.*daemon"`).

### GitHub CLI auth with existing PAT

**Problem:** `gh auth status` shows not logged in even though `~/.git-credentials` has a PAT.

**Fix:** Extract token and auth non-interactively:
```bash
cut -d: -f3 ~/.git-credentials | cut -d@ -f1 | gh auth login --with-token
```

## OpenCLI Extension (Chrome)

OpenCLI drives the user's real Chrome/Chromium via a browser-bridge extension + local daemon, reusing existing login sessions. Zero per-platform cookie configuration for desktop channels.

### Extension connection requirements

The extension service worker connects to the daemon via WebSocket at `ws://localhost:19825/ext`. For this to work:

1. **Chromium must be running.** The extension's service worker is only active when the browser is open.
2. The extension must be installed (Chrome Web Store or "Load unpacked").
3. The `debugger` permission must be granted (Chrome will prompt on first use).

**Pi memory constraint:** Chromium is heavy on the Pi (905MB total RAM). Expect ~174MB+ RSS for a single renderer. The system may swap heavily. Close other tabs and unnecessary processes before starting Chromium.

### Installation (dev/unpacked, for Pi)

When Chrome Web Store is blocked or `npm install` times out:

```bash
# Download extension
curl -sL --connect-timeout 10 -o /tmp/opencli-extension.zip \
  "https://github.com/jackwener/OpenCLI/releases/download/v1.8.5/opencli-extension-v1.0.20.zip"
unzip -o /tmp/opencli-extension.zip -d /tmp/opencli-ext

# Install in Chromium:
# 1. Open chromium, go to chrome://extensions
# 2. Enable "Developer mode" (toggle top-right)
# 3. Click "Load unpacked" → select /tmp/opencli-ext
# 4. Grant the "debugger" permission when prompted
```

The extension ID will be random when loaded via "Load unpacked" (not the store ID `ildkmabpimmkaediidaifkhjpohdnifk`). The daemon discovers it automatically.

### Verifying connection

```bash
opencli daemon status
# Look for: "Extension: connected (vX.Y.Z)"
```

If "Extension: disconnected", the most common cause is Chromium not running. Start Chromium and wait 5-10 seconds for the service worker to initialize.

### Upgrading OpenCLI

```bash
# When npm registry is blocked, use mirror:
npm install -g @jackwener/opencli --registry=https://registry.npmmirror.com

# If ENOTEMPTY error, remove old dir first:
rm -rf ~/.hermes/node/lib/node_modules/@jackwener/opencli
npm install -g @jackwener/opencli --registry=https://registry.npmmirror.com

# Restart daemon to pick up new version:
opencli daemon restart
```

### xiaohongshu / reddit are built-in adapters

These are NOT separate plugins — they are built into OpenCLI. Verify with:

```bash
opencli list | grep -A5 "xiaohongshu\|reddit"
```

Both require the user to be logged into the platform in the browser. Use `opencli xiaohongshu login` or `opencli reddit login` to open the login page in Chromium, or navigate manually via VNC.

## Channel Configuration

After base install, channels needing user input:

| Channel | Auth Method | Command |
|---------|------------|---------|
| Twitter/X | Cookie | `agent-reach configure twitter-cookies "PASTED_STRING"` |
| 小宇宙 | Groq API Key | `agent-reach configure groq-key gsk_xxxxx` |
| LinkedIn | Cookie | Cookie-Editor export |

### 雪球 (Xueqiu) — Manual Config Required

`agent-reach configure` does NOT have a `xueqiu-cookies` option. Must manually edit `~/.agent-reach/config.yaml`:

```yaml
xueqiu_cookie: "cookiesu=...; xq_a_token=...; xq_id_token=...; ..."
```

The channel reads `xueqiu_cookie` from config (see `agent_reach/channels/xueqiu.py`).

### Extracting Cookies from HTTP Header

When the user provides a full HTTP request header (from Cookie-Editor or browser dev tools), extract only the `Cookie:` line value — the `key=value; key=value` string after `Cookie: `.

### Verifying Channels

```bash
source ~/.agent-reach-venv/bin/activate

# Xueqiu
python3 -c "
from agent_reach.channels.xueqiu import XueqiuChannel
ch = XueqiuChannel()
print(ch.check())
print(ch.search_stock('茅台', 3))
print(ch.get_hot_stocks(5))
"

# Twitter auth status
~/.local/bin/twitter status

# Bilibili (no auth needed)
~/.local/bin/bili search '测试'

# OpenCLI daemon
curl -s -H "X-OpenCLI: test" http://localhost:19825/status
```

## Tool Locations

| Tool | Path |
|------|------|
| agent-reach | `~/.agent-reach-venv/bin/agent-reach` |
| twitter-cli | `~/.local/bin/twitter` |
| bili-cli | `~/.local/bin/bili` |
| opencli | `~/.hermes/node/bin/opencli` |
| yt-dlp | `~/.agent-reach-venv/bin/yt-dlp` |
| Config | `~/.agent-reach/config.yaml` |
| XiaoYuZhou | `~/.agent-reach/tools/xiaoyuzhou/transcribe.sh` |

## Files & Paths

| Purpose | Path |
|---------|------|
| Config & tokens | `~/.agent-reach/` |
| Upstream tool repos | `~/.agent-reach/tools/` |
| Venv (if used) | `~/.agent-reach-venv/` |
| Agent skill | `~/.agents/skills/agent-reach/` |
| Temporary files | `/tmp/` |

## References

- `references/pip-on-slow-pi.md` — Pip install pattern for slow/network-constrained Pi (split into stages, avoid VPN)
- `references/hermes-upgrade-pi.md` — Hermes Agent upgrade on Pi: git checkout -f vs reset --hard, versioning confusion, cnb.cool mirror
- `references/vnc-wayvnc-pi.md` — VNC remote desktop setup on Pi with wayvnc (see also devops/vnc-remote-desktop skill)