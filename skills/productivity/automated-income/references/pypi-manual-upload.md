# PyPI Manual Upload (No build/twine)

When `pip install build twine` fails (slow Pi, venv issues), upload directly via Python urllib.

## Build sdist tarball with PKG-INFO

```python
import tarfile, io, os, re

PKG_DIR = "/path/to/package"
with open(os.path.join(PKG_DIR, "setup.py")) as f:
    setup_text = f.read()
version = re.search(r"version='([^']+)'", setup_text).group(1)
name = re.search(r"name='([^']+)'", setup_text).group(1)

# Normalized name uses underscores for the filename
norm_name = name.replace("-", "_")
filename = f"{norm_name}-{version}.tar.gz"

# Generate PKG-INFO (Metadata-Version: 2.1 required)
pkg_info = f"""Metadata-Version: 2.1
Name: {name}
Version: {version}
Summary: Short description
Home-page: https://github.com/user/repo
Author: author
Author-email: email@example.com
License: MIT
Description-Content-Type: text/markdown
Requires-Python: >=3.8

Long description here.
"""

# Build tarball with PKG-INFO at the right location
with tarfile.open(filename, "w:gz") as tar:
    info = tarfile.TarInfo(f"{name}-{version}/PKG-INFO")
    info.size = len(pkg_info)
    tar.addfile(info, io.BytesIO(pkg_info.encode()))
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d not in ('.git','dist','build') 
                   and not d.endswith('.egg-info') and d != '__pycache__']
        for f in files:
            if f.endswith('.pyc') or f.endswith('.pyo') or f == 'PKG-INFO':
                continue
            full = os.path.join(root, f)
            tar.add(full, arcname=f"{name}-{version}/{os.path.relpath(full, PKG_DIR)}")
```

## Upload to PyPI

```python
import urllib.request, hashlib

with open(filename, "rb") as f:
    file_data = f.read()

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
    ("summary", "Short summary"),
    ("description", "Description"),
    ("description_content_type", "text/markdown"),
    ("author", "author"),
    ("author_email", "email"),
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
resp = urllib.request.urlopen(req, timeout=30)
print(f"Status: {resp.status}")  # 200 = success
```

## Key Pitfalls

- **Filename must use underscores**: `ai_agent_toolkit-1.0.0.tar.gz` not `ai-agent-toolkit-1.0.0.tar.gz`
- **PKG-INFO required at correct path**: Must be `{name}-{version}/PKG-INFO` inside the tarball
- **metadata_version**: Must be "2.1"
- **Token masking**: When using in shell scripts, write the token to a file first (read from file in Python) to avoid shell masking/truncation issues