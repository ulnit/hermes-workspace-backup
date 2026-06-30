# PyPI Stdlib Upload (No build/twine required)

## Token Setup

PyPI no longer supports password auth (May 2026). Generate API token:
1. https://pypi.org/manage/account/token/
2. Name: `hermes-agent`, Scope: "Entire account"
3. Save to temp file: `echo 'pypi-AgE...' > /tmp/pypi_token.txt`

## Upload Script (Python stdlib only)

```python
#!/usr/bin/env python3
"""Upload a Python package to PyPI using only stdlib — no build/twine needed."""
import tarfile, io, os, hashlib, urllib.request, re

PKG_DIR = "/path/to/package"
DIST_DIR = os.path.join(PKG_DIR, "dist")
os.makedirs(DIST_DIR, exist_ok=True)

# ---- 1. Read package metadata ----
with open(os.path.join(PKG_DIR, "setup.py")) as f:
    setup_text = f.read()
version = re.search(r"version='([^']+)'", setup_text).group(1)
name = re.search(r"name='([^']+)'", setup_text).group(1)
norm_name = name.replace("-", "_")  # CRITICAL: filename uses underscores

# ---- 2. Generate PKG-INFO ----
pkg_dirname = f"{name}-{version}"
pkg_info = f"""Metadata-Version: 2.1
Name: {name}
Version: {version}
Summary: Your package summary
Home-page: https://github.com/user/{name}
Author: username
Author-email: user@example.com
License: MIT
Description-Content-Type: text/markdown
Classifier: Development Status :: 5 - Production/Stable
Classifier: Intended Audience :: Developers
Classifier: Programming Language :: Python :: 3
Requires-Python: >=3.8

Your package description here.
"""

# ---- 3. Build sdist tarball ----
filename = f"{norm_name}-{version}.tar.gz"
tgz_path = os.path.join(DIST_DIR, filename)

with tarfile.open(tgz_path, "w:gz") as tar:
    # PKG-INFO MUST be first and at the right path
    info = tarfile.TarInfo(f"{pkg_dirname}/PKG-INFO")
    info.size = len(pkg_info)
    tar.addfile(info, io.BytesIO(pkg_info.encode()))
    
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d not in ('.git','dist','build')
                   and not d.endswith('.egg-info') and d != '__pycache__']
        for f in files:
            if f.endswith('.pyc') or f == 'PKG-INFO':
                continue
            full = os.path.join(root, f)
            tar.add(full, arcname=f"{pkg_dirname}/{os.path.relpath(full, PKG_DIR)}")

# ---- 4. Upload to PyPI ----
with open("/tmp/pypi_token.txt") as f:
    token = f.read().strip()
with open(tgz_path, "rb") as f:
    file_data = f.read()

md5 = hashlib.md5(file_data).hexdigest()
sha256 = hashlib.sha256(file_data).hexdigest()
blake2 = hashlib.blake2b(file_data, digest_size=32).hexdigest()
boundary = "==hermes=="

# Required form fields for PyPI legacy upload API
parts = [
    (":action", "file_upload"),
    ("protocol_version", "1"),
    ("name", name),
    ("version", version),
    ("filetype", "sdist"),
    ("pyversion", "source"),
    ("md5_digest", md5),
    ("sha256_digest", sha256),
    ("blake2_256_digest", blake2),
    ("metadata_version", "2.1"),
    ("summary", "Your package summary"),
    ("description", "Your package description"),
    ("description_content_type", "text/markdown"),
    ("author", "username"),
    ("author_email", "user@example.com"),
    ("home_page", f"https://github.com/user/{name}"),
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
        "Authorization": f"token {token}",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "hermes-agent",
    },
    method="POST",
)

try:
    resp = urllib.request.urlopen(req, timeout=30)
    print(f"Status: {resp.status} — ✅ PUBLISHED!")
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode()[:500]}")

# ---- 5. Verify ----
import json
resp = urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json")
data = json.load(resp)
print(f"Verified: {data['info']['name']} {data['info']['version']} at {data['info']['package_url']}")
```

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Filename 'X' is invalid, should be 'Y'` | Hyphens in filename | Use `name.replace('-', '_')` for the filename |
| `PKG-INFO not found` | Missing or misplaced PKG-INFO | Must be at `<name>-<version>/PKG-INFO` inside tarball |
| `403 Invalid authentication` | Token truncated or wrong format | Use full `pypi-AgE...` token, read from file to avoid masking |
| `None is not a valid metadata version` | Missing `metadata_version` field | Add `("metadata_version", "2.1")` |
| `'' is an invalid value for Name` | Missing required form fields | Include all required fields listed above |
| `pip install` timeout or PEP 668 | Pi environment constraints | Use stdlib upload (this script), skip build/twine |