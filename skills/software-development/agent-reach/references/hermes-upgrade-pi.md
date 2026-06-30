# Hermes Agent Upgrade on Raspberry Pi

## Versioning note

Hermes uses date-based git tags (v2026.6.19, v2026.5.29) but the package itself reports semver (0.15.1, 0.17.0). The version is in `pyproject.toml`, not git tags. Use `pip show hermes-agent` to verify.

## Upgrade procedure

### Step 1: Use cnb.cool mirror (faster in China)

```bash
cd ~/.hermes/hermes-agent
# Check remotes
git remote -v
# origin should be cnb.cool for China access
```

### Step 2: Clean stale locks

```bash
rm -f ~/.hermes/hermes-agent/.git/shallow.lock ~/.hermes/hermes-agent/.git/index.lock
```

### Step 3: Shallow fetch

```bash
GIT_TERMINAL_PROMPT=0 git fetch --depth=1 origin main
```

### Step 4: Checkout (preferred over git reset --hard)

`git reset --hard origin/main` often TIMES OUT on Pi (2733+ files, slow I/O). Use `git checkout -f` instead:

```bash
# This is faster than git reset --hard
git checkout -f origin/main
# Then reattach to main branch
git checkout -B main origin/main
```

### Step 5: Reinstall dependencies

```bash
source venv/bin/activate
pip install -e .
```

This can take 5-10 minutes on Pi. The notify_on_complete pattern works well:

```bash
terminal(command="cd ~/.hermes/hermes-agent && source venv/bin/activate && pip install -e .", background=true, notify_on_complete=true)
```

### Verify

```bash
pip show hermes-agent | grep Version
# Should show: Version: 0.17.0 (or latest)
```

## Pitfalls

- `git reset --hard` times out at ~65% progress on Pi with 2733 files. Use `git checkout -f` instead.
- `.git/index.lock` may persist after a timeout. Always `rm -f` before retrying.
- `hermes --version` command itself may time out. Use `pip show hermes-agent` to verify.
- After upgrade, the gateway needs a restart (`hermes gateway restart`) for changes to take effect.