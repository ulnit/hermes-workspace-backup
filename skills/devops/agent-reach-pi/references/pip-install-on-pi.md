# pip Install Workarounds on Raspberry Pi

## The Problem

Raspberry Pi arm64 has slow pip installs due to:
1. Many packages lack pre-built arm64 wheels on PyPI
2. C extensions (pycryptodome, lxml, numpy) must compile from source
3. Network latency to PyPI (especially from China)
4. pipx adds overhead with venv creation

## Mirror Strategy

Use these mirrors in order of preference:

| Mirror | URL | Best For |
|--------|-----|----------|
| piwheels | `https://www.piwheels.org/simple` | Pre-built arm64 wheels |
| Tsinghua | `https://pypi.tuna.tsinghua.edu.cn/simple` | Fast in China, good coverage |
| Aliyun | `https://mirrors.aliyun.com/pypi/simple` | Backup mirror |

## pipx Install Patterns

```bash
# pipx with Tsinghua mirror
PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple pipx install PACKAGE

# pipx with piwheels (arm64 wheels)
PIP_INDEX_URL=https://www.piwheels.org/simple pipx install PACKAGE
```

## When pipx fails: manual venv

Some packages (like xiaohongshu-cli) have too many deps for pipx's timeout. Use a manual venv:

```bash
python3 -m venv ~/.local/share/PACKAGE-venv
~/.local/share/PACKAGE-venv/bin/pip install -i https://pypi.tuna.tsinghua.edu.cn/simple PACKAGE
ln -s ~/.local/share/PACKAGE-venv/bin/COMMAND ~/.local/bin/COMMAND
```

## Git-based installs: clone first, pipx local

When `pipx install 'git+https://...'` fails with GnuTLS error:

```bash
git clone --depth 1 REPO_URL /tmp/REPO
pipx install --force /tmp/REPO
```

This works because `git clone` handles TLS differently than pipx's git fetch.

## Background installs for slow packages

For packages with 50+ deps (camoufox, pycryptodome, etc.), use background mode:

```bash
# In terminal tool
terminal(background=true, notify_on_complete=true, timeout=300)
```