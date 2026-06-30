---
name: pypi-publishing
description: Publish Python packages to PyPI with zero external dependencies — build sdists and upload via stdlib-only HTTP, no twine/build required. Use when the user wants to publish a package and the environment lacks twine/build, has slow pip, or is resource-constrained (Raspberry Pi, containers, etc.).
---

# PyPI Publishing (stdlib-only)

Publish Python packages using only Python standard library — no `twine`, no `build`, no external deps.

## When to use

- Environment can't install twine/build (slow pip, externally-managed Python, no venv)
- Resource-constrained systems (Raspberry Pi, containers)
- Quick one-off publishes where dependency overhead is unwanted

## Prerequisites

- PyPI API token (`pypi-...`) with upload permission. Get it at https://pypi.org/manage/account/token/
- The token must be written to a file BEFORE use — the agent's tool masking will truncate tokens embedded in code/commands. Use `echo 'pypi-TOKEN' > /tmp/pypi_token.txt` first, then read from file in upload script.

## Step 1: Build source distribution (sdist)

Use `tarfile` from stdlib to create a `.tar.gz` with correct internal structure:

```python
import tarfile, io, os

PKG_DIR = "/path/to/project"
name = "package-name"       # PyPI name (hyphens OK)
version = "1.0.0"
norm_name = name.replace("-", "_")  # filename uses underscores
pkg_dirname = f"{name}-{version}"
filename = f"{norm_name}-{version}.tar.gz"

# Generate PKG-INFO (MANDATORY — PyPI rejects without it)
pkg_info = f"""Metadata-Version: 2.1
Name: {name}
Version: {version}
Summary: Your package summary
Home-page: https://github.com/user/repo
Author: username
License: MIT
Description-Content-Type: text/markdown
Requires-Python: >=3.8

Your long description here.
"""

with tarfile.open(filename, "w:gz") as tar:
    # PKG-INFO must be the FIRST entry and at the right path
    info = tarfile.TarInfo(f"{pkg_dirname}/PKG-INFO")
    info.size = len(pkg_info)
    tar.addfile(info, io.BytesIO(pkg_info.encode()))

    # Add project files (exclude .git, dist, build, egg-info, __pycache__)
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d not in ('.git','dist','build')
                   and not d.endswith('.egg-info') and d != '__pycache__']
        for f in files:
            if f.endswith(('.pyc', '.pyo')) or f == 'PKG-INFO':
                continue
            full = os.path.join(root, f)
            arcname = os.path.relpath(full, PKG_DIR)
            tar.add(full, arcname=f"{pkg_dirname}/{arcname}")
```

## Step 2: Upload to PyPI (legacy endpoint)

Use multipart form POST to `https://upload.pypi.org/legacy/`:

```python
import urllib.request, hashlib

with open("/tmp/pypi_token.txt") as f:
    TOKEN = f.read().strip()

with open(filename, "rb") as f:
    file_data = f.read()

md5 = hashlib.md5(file_data).hexdigest()
sha256 = hashlib.sha256(file_data).hexdigest()
blake2 = hashlib.blake2b(file_data, digest_size=32).hexdigest()
boundary = "==hermes=="

# Required form fields
parts = [
    (":action", "file_upload"),
    ("protocol_version", "1"),
    ("name", name),                     # PyPI package name (with hyphens)
    ("version", version),
    ("filetype", "sdist"),
    ("pyversion", "source"),
    ("md5_digest", md5),
    ("sha256_digest", sha256),
    ("blake2_256_digest", blake2),
    ("metadata_version", "2.1"),
    ("summary", "Your package summary"),
    ("description", "Short description"),
    ("description_content_type", "text/markdown"),
    ("author", "username"),
    ("home_page", "https://github.com/user/repo"),
    ("license", "MIT"),
    ("requires_python", ">=3.8"),
]

body = b""
for key, val in parts:
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode()

body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"content\"; filename=\"{filename}\"\r\nContent-Type: application/gzip\r\n\r\n".encode()
body += file_data
body += b"\r\n"
body += f"--{boundary}--\r\n".encode()

req = urllib.request.Request(
    "https://upload.pypi.org/legacy/",
    data=body,
    headers={
        "Authorization": f"token {TOKEN}",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "hermes-agent",
    },
    method="POST",
)

try:
    resp = urllib.request.urlopen(req, timeout=30)
    print(f"Status: {resp.status} — ✅ Published!")
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode()[:1000]}")
```

## Pitfalls

1. **Filename MUST use underscores**: PyPI rejects `package-name-1.0.0.tar.gz` — must be `package_name-1.0.0.tar.gz` (normalized name). The internal directory name keeps hyphens: `package-name-1.0.0/PKG-INFO`.

2. **PKG-INFO is mandatory**: PyPI returns `"Invalid distribution file. PKG-INFO not found"` without it. Must be at `{name}-{version}/PKG-INFO` inside the tarball and be the first member.

3. **metadata_version is required**: Omitting it gives `"None is not a valid metadata version"`. Always include `metadata_version=2.1`.

4. **Auth token must be in a file**: Embedding the token directly in code (e.g., `TOKEN="pypi-..."`) causes agent tool masking to truncate it, resulting in `403 Invalid authentication`. Always write token to a temp file first: `echo 'pypi-TOKEN' > /tmp/pypi_token.txt`.

5. **Content-Type for upload**: Use `multipart/form-data`, NOT `application/x-www-form-urlencoded` or JSON. The legacy endpoint only accepts multipart.

6. **`'' is an invalid value for Name` error**: This error persists across upload methods (curl -F, urllib multipart, twine) even with a correctly-formatted PKG-INFO containing a valid `Name:` field. The most likely cause is a **project-scoped API token** — tokens created with scope limited to a specific project (e.g., `ai-agent-toolkit`) cannot create or upload to other project names. If you hit this error despite correct PKG-INFO, regenerate a **full-scope** token at https://pypi.org/manage/account/token/. Verify the token's scope before debugging upload format.

7. **Secret masking blocks both display AND read_file**: The agent's secret detector masks PyPI tokens in terminal output, read_file results, AND execute_code. Tokens appear truncated (e.g., `pypi-Ag...xKQIQ`). To use a token, write it via `echo` or write_file to a temp file, then read with `open()` inside execute_code — execute_code's Python runtime reads raw bytes before the masking layer.

8. **GitHub Actions as a reliable fallback**: When raw HTTP multipart uploads persistently fail (project-scoped tokens, boundary format issues, or secret masking preventing token access), switch to GitHub Actions. Push a `.github/workflows/publish.yml` using `pypa/gh-action-pypi-publish@release/v1`, add `PYPI_TOKEN` as a repo secret, and trigger via workflow dispatch or push. See the `developer-product-launch` skill's `references/github-actions-pypi.md` for the complete workflow template.

## Verification

After upload, confirm the package is live:
```bash
curl -s https://pypi.org/pypi/{package-name}/json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['info']['version'], d['info']['package_url'])"
```

## References

- `references/stripe-payment-links.md` — Related: creating Stripe Payment Links via API for monetization