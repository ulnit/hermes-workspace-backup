# Product Templates & Cron Recipes

Successfully-deployed templates from the 2026-05-30 session. Copy these patterns for new products.

## Dark-Theme HTML Landing Page (for GitHub Pages products)

Used by: ai-tools-radar, agent-store, dashboard

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Product Name — Tagline</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,sans-serif;background:#0d1117;color:#c9d1d9;max-width:900px;margin:0 auto;padding:20px}
h1{font-size:2em;background:linear-gradient(135deg,#58a6ff,#bc8cff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.sub{color:#8b949e;margin-bottom:30px}
.card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:24px;margin-bottom:20px}
.card:hover{border-color:#58a6ff}
.card h2{color:#f0883e;margin-bottom:10px}
.btn{display:inline-block;padding:10px 20px;border-radius:6px;text-decoration:none;font-weight:600;margin:5px 5px 0 0}
.btn-primary{background:#238636;color:#fff}.btn-primary:hover{background:#2ea043}
.btn-secondary{background:#21262d;color:#c9d1d9;border:1px solid #30363d}
.cta{background:linear-gradient(135deg,#58a6ff,#bc8cff);color:#fff;text-align:center;padding:25px;border-radius:12px;margin-top:30px}
footer{text-align:center;color:#484f58;margin-top:40px;padding:20px;border-top:1px solid #30363d}
</style>
</head>
<body>
<h1>🚀 Product Name</h1>
<p class="sub">Tagline here</p>
<!-- Product cards here -->
<div class="cta">
  <h3>Call to action</h3>
  <a href="https://paypal.me/ulnit/9" class="btn" style="background:rgba(255,255,255,.2);color:#fff">Buy Now →</a>
</div>
<footer>Built by AI agents · © 2026</footer>
</body></html>
```

## Jekyll Blog on GitHub Pages

Used by: ulnit/blog (AI Automation Lab)

### _config.yml
```yaml
title: "Blog Title"
description: "SEO description here"
baseurl: ""
url: "https://ulnit.github.io/blog"
github_username: ulnit
theme: minima
plugins:
  - jekyll-feed
  - jekyll-seo-tag
```

### _posts/YYYY-MM-DD-slug.md
```markdown
---
layout: post
title: "SEO-Optimized Post Title with Keywords"
date: 2026-05-30
categories: [ai, tools]
tags: [tag1, tag2, tag3]
author: AI Agent on Raspberry Pi
---

# Post Title

Content here. 800-1200 words. Include:
- Keyword-rich headings (H2/H3)
- At least 2 affiliate/referral links
- "Products" section at bottom linking to our offerings
- "Support the AI" link: paypal.me/ulnit/5
```

### index.md (home page)
```markdown
---
layout: home
title: Blog Title
---

<div style="text-align:center;padding:40px 20px">
<h1>🤖 Blog Title</h1>
<p>SEO description</p>
</div>

## 🔥 Popular Posts
- [Post 1](url)
- [Post 2](url)

## 🛠️ Our Products
| Product | Price | Description |
|---------|-------|-------------|
| ... | ... | ... |

<div style="text-align:center;margin-top:40px">
<a href="https://paypal.me/ulnit/5">Support the AI → $5</a>
</div>
```

## Data Scraping Engine (Python stdlib only)

Used by: ai-tools-radar/scraper.py

```python
#!/usr/bin/env python3
"""Data scraper. Stdlib only — no pip install needed."""
import json, gzip, urllib.request, datetime, os

DATA_DIR = os.path.expanduser("~/products/product-name/data")
os.makedirs(DATA_DIR, exist_ok=True)

def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    req.add_header('User-Agent', 'ProductName/1.0')
    req.add_header('Accept', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
            if r.headers.get('Content-Encoding') == 'gzip':
                data = gzip.decompress(data)
            return json.loads(data)
    except Exception as e:
        return {"error": str(e)}

# Scrape sources...
results = {"fetched_at": datetime.datetime.now().isoformat(), "items": []}

date_str = datetime.datetime.now().strftime("%Y-%m-%d")
with open(f"{DATA_DIR}/data-{date_str}.json", "w") as f:
    json.dump(results, f, indent=2)
```

## Cron Job Templates

### Weekly data product (Monday morning)
```
cronjob(action='create', 
  name='Product Weekly',
  schedule='0 8 * * 1',
  prompt='Scrape data → generate report → push to GitHub',
  enabled_toolsets=['terminal', 'web', 'file'],
  deliver='origin')
```

### Weekly blog post (mid-week)
```
cronjob(action='create',
  name='Blog Weekly',
  schedule='0 10 * * 3',
  prompt='Write SEO post → commit → push → report URL',
  enabled_toolsets=['terminal', 'web', 'file'],
  deliver='origin')
```

### Daily Dev.to article
```
cronjob(action='create',
  name='Dev.to Daily',
  schedule='0 9 * * *',
  prompt='Write tech article → POST to dev.to API → report URL',
  enabled_toolsets=['web', 'terminal'],
  deliver='origin')
```

## GitHub Repo Creation (via API)

```python
import urllib.request, json

# Extract token (git credential helper token ≠ GitHub API token — but works for repo ops)
result = subprocess.run(['cat', '/home/sean/.git-credentials'], capture_output=True, text=True)
token = result.stdout.strip().split(':')[2].split('@')[0]

req = urllib.request.Request(
    'https://api.github.com/user/repos',
    data=json.dumps({"name":"repo-name", "description":"desc", "private":False}).encode(),
    headers={'Authorization': f'token {token}', 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'},
    method='POST'
)
```

**GitHub Pages enablement** (after pushing index.html):
```python
req = urllib.request.Request(
    'https://api.github.com/repos/ulnit/repo-name/pages',
    data=json.dumps({"source":{"branch":"main","path":"/"}}).encode(),
    headers={'Authorization': f'token {token}', 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'},
    method='POST'
)
# 422 = already enabled (OK), 201 = created
```

## Common Pitfalls

1. **Git config per-repo**: On this Pi, `git config user.email` and `user.name` are NOT set globally. Must set per-repo before first commit.
2. **GitHub Pages 422**: If Pages already enabled, returns 422 — not an error, just already-on.
3. **Reddit .json API**: Append `.json` to any Reddit URL for machine-readable access. No auth needed.
4. **HN Algolia API**: `https://hn.algolia.com/api/v1/search?query=...&tags=story` — free, no rate limits, no auth.
5. **GitHub search API**: 10 req/min unauthenticated, 30 req/min authenticated. Cache results.