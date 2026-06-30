# PyPI Upload via Python stdlib (no pip/build/twine)

Use when `pip install build twine` fails — PEP 668 externally-managed environment, venv too slow on Pi, etc.

## Working Script

Save as `upload_pypi.py`, run with `python3 upload_pypi.py`:

```python
import tarfile, io, os, hashlib, urllib.request

PKG_DIR = "/path/to/package"
DIST_DIR = os.path.join(PKG_DIR, "dist")
os.makedirs(DIST_DIR, exist_ok=True)

# Read metadata from setup.py
import re
with open(os.path.join(PKG_DIR, "setup.py")) as f:
    setup = f.read()
name = re.search(r"name='([^']+)'", setup).group(1)
version = re.search(r"version='([^']+)'", setup).group(1)

# Filename uses underscores (normalized name), not hyphens
norm_name = name.replace("-", "_")
filename = f"{norm_name}-{version}.tar.gz"
tgz_path = os.path.join(DIST_DIR, filename)
pkg_dirname = f"{name}-{version}"

# PKG-INFO (required by PyPI)
pkg_info = f"""Metadata-Version: 2.1
Name: {name}
Version: {version}
Summary: Your package summary
Home-page: https://github.com/user/{name}
Author: username
Author-email: email@example.com
License: MIT
Description-Content-Type: text/markdown
Classifier: Development Status :: 5 - Production/Stable
Classifier: Intended Audience :: Developers
Classifier: License :: OSI Approved :: MIT License
Classifier: Programming Language :: Python :: 3
Requires-Python: >=3.8

Package description here.
"""

# Build tarball
with tarfile.open(tgz_path, "w:gz") as tar:
    # PKG-INFO must be at <name>-<version>/PKG-INFO
    info = tarfile.TarInfo(f"{pkg_dirname}/PKG-INFO")
    info.size = len(pkg_info)
    tar.addfile(info, io.BytesIO(pkg_info.encode()))
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d not in ('.git','dist','build') 
                   and not d.endswith('.egg-info') and d != '__pycache__']
        for f in files:
            if f.endswith('.pyc') or f.endswith('.pyo') or f == 'PKG-INFO':
                continue
            full = os.path.join(root, f)
            arcname = os.path.relpath(full, PKG_DIR)
            tar.add(full, arcname=f"{pkg_dirname}/{arcname}")

# Upload to PyPI
with open(tgz_path, "rb") as f:
    file_data = f.read()

# Token: read from file to avoid masking truncation in execute_code
with open("/tmp/pypi_token.txt") as f:
    token = f.read().strip()

md5 = hashlib.md5(file_data).hexdigest()
sha256 = hashlib.sha256(file_data).hexdigest()
blake2 = hashlib.blake2b(file_data, digest_size=32).hexdigest()
boundary = "==hermes=="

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
    ("description", "Brief description"),
    ("description_content_type", "text/markdown"),
    ("author", "username"),
    ("author_email", "email@example.com"),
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
    print(f"✅ Published! Status: {resp.status}")
except urllib.error.HTTPError as e:
    print(f"❌ HTTP {e.code}: {e.read().decode()[:500]}")
```

## Critical Rules

1. **Distribution filename uses underscores**: `ai_agent_toolkit-1.0.0.tar.gz` ✅, `ai-agent-toolkit-1.0.0.tar.gz` ❌. Internal directory name keeps hyphens: `ai-agent-toolkit-1.0.0/`.
2. **PKG-INFO required at root**: `ai-agent-toolkit-1.0.0/PKG-INFO` with `Metadata-Version: 2.1` header.
3. **Token masking**: `execute_code` truncates `pypi-AgE...` tokens. Write token to file first via `terminal` tool, then read from file in the script.
4. **Auth header**: `Authorization: token pypi-...` — NOT `Bearer` and NOT base64-encoded.
5. **Endpoint**: POST to `https://upload.pypi.org/legacy/` with multipart/form-data.
6. **Required form fields**: `:action`, `protocol_version`, `name`, `version`, `filetype`, `pyversion`, `md5_digest`, `metadata_version`, `summary`, `description`, `author`, `author_email`, `home_page`, `license`, `requires_python`, plus `content` (the file).
7. **Verify after upload**: `curl -s https://pypi.org/pypi/<name>/json | python3 -c "import sys,json; print(json.load(sys.stdin)['info']['version'])"`