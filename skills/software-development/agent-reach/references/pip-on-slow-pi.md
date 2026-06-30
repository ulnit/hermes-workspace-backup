# Pip Install Pattern for Slow / Network-Constrained Pi

When `pip install <url>` times out (common on Raspberry Pi with China network), split the operation into stages.

## The Pattern

```bash
# 1. Download the zip/archive directly (curl handles slow connections better than pip)
curl -sL --connect-timeout 30 --max-time 120 -o /tmp/pkg.zip <URL>

# 2. Pre-install build dependencies (they're small and from piwheels, fast)
pip install hatchling   # or whatever build backend the package needs

# 3. Install the package WITHOUT build isolation and WITHOUT runtime deps
pip install --no-build-isolation --no-deps /tmp/pkg.zip

# 4. Install runtime dependencies separately (these are the big ones)
pip install dep1 dep2 dep3 ...
```

## Why This Works

- **Step 1**: `curl` is more resilient to slow/unstable connections than pip's downloader. If it fails, retry is cheap (no venv state to worry about).
- **Step 2**: Build deps (hatchling, setuptools, etc.) are tiny and served from piwheels.org which is fast on arm64.
- **Step 3**: `--no-build-isolation` skips the pip-managed build env (which downloads build deps into a temp dir, often timing out). `--no-deps` skips runtime deps so the package installs instantly.
- **Step 4**: Runtime deps can be installed with a generous timeout. piwheels.org serves pre-built arm64 wheels for most packages.

## Pitfalls

- **VPN makes it worse**: VPN speed is ~8-10KB/s — pip will timeout even faster. Only use VPN for the initial curl download (if GitHub is blocked), then **stop VPN before pip install**. piwheels.org and PyPI are accessible without VPN and much faster via eth0.
- **`--no-build-isolation` needs build deps pre-installed**: If the package uses `hatchling` (most modern packages), install it first. If it uses `setuptools`, that's usually already in the venv.
- **Don't combine steps**: Running `pip install /tmp/pkg.zip` (full install) will timeout. Split it.
- **yt-dlp is large** (~3MB): This is the biggest dependency. If it times out, install it separately with a 600s timeout.
- **pip log appears stuck**: The log output is buffered. A process showing the same lines for minutes may still be making progress. Check `uptime_seconds` via `process(action='poll')` — if it's increasing, the install is still running.

## Real Example (Agent Reach on Pi, arm64, China network)

```bash
# Failed: pip install https://github.com/.../main.zip  → timeout after 300s
# Fixed:
python3 -m venv ~/.agent-reach-venv
source ~/.agent-reach-venv/bin/activate
curl -sL -o /tmp/agent-reach.zip https://github.com/Panniantong/agent-reach/archive/main.zip
pip install hatchling
pip install --no-build-isolation --no-deps /tmp/agent-reach.zip
pip install feedparser loguru python-dotenv pyyaml requests rich yt-dlp  # timeout=600
```