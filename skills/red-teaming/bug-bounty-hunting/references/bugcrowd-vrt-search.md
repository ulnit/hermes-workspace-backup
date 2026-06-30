# Bugcrowd VRT Taxonomy Search

How to programmatically search the Bugcrowd VRT (Vulnerability Rating Taxonomy) tree to find the exact category, subcategory, and variant IDs for a submission. Also covers extracting `availableTargets` (program scope) from the submission edit page's React props.

## Fetching the VRT Tree

Requires valid Bugcrowd session cookies. The VRT endpoint (`/vrt.json`) returns the full taxonomy:

```python
import urllib.request, ssl, json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

session = "<_bugcrowd_session JWT>"
crowd = "<_crowdcontrol_session_key>"
cookie = f"_bugcrowd_session={session}; _crowdcontrol_session_key={crowd}"

req = urllib.request.Request("https://bugcrowd.com/vrt.json", headers={
    "Cookie": cookie, "Accept": "application/json", "User-Agent": "Mozilla/5.0"
})
resp = urllib.request.urlopen(req, timeout=15, context=ctx)
data = json.loads(resp.read().decode())
```

VRT is a three-level hierarchy: `category → subcategory → variant`. Each node has `id`, `name`, `type`, and optional `priority` (1-5, lower = more severe).

## Recursive Search Functions

```python
def search_tree(children, path="", keywords=None):
    """Recursively search VRT tree for keyword matches."""
    if keywords is None:
        keywords = ['information', 'disclosure', 'secret', 'header', 'misconfig']
    
    results = []
    for node in children:
        name = node.get('name', '')
        nid = node.get('id', '')
        ntype = node.get('type', '')
        priority = node.get('priority', '')
        current = f"{path} > {name}" if path else name
        
        for kw in keywords:
            if kw in name.lower() or kw in nid.lower():
                results.append((current, nid, ntype, priority))
                break
        
        if 'children' in node and node['children']:
            results.extend(search_tree(node['children'], current, keywords))
    return results

def find_node(children, target_id, path=""):
    """Find a specific node by ID and print its full subtree."""
    for node in children:
        name = node.get('name', '')
        nid = node.get('id', '')
        current = f"{path} > {name}" if path else name
        
        if target_id in nid.lower():
            print(f"FOUND: [{node.get('type')}] {current} (id={nid}, pri={node.get('priority','?')})")
            if 'children' in node:
                for child in node['children']:
                    print(f"  └─ [{child.get('type')}] {child.get('name')} (id={child.get('id')}, pri={child.get('priority','?')})")
            return True
        if 'children' in node:
            if find_node(node['children'], target_id, current):
                return True
    return False
```

## Extracting availableTargets (Program Scope) from Edit Page

```python
import re, json

idx = html.find('availableTargets')
chunk = html[idx:idx+3000]
start = chunk.find('[')
depth = 0
end = -1
for i in range(start, len(chunk)):
    if chunk[i] == '[': depth += 1
    elif chunk[i] == ']':
        depth -= 1
        if depth == 0:
            end = i
            break

targets_json = chunk[start:end+1].replace('&quot;', '"')
targets = json.loads(targets_json)
for t in targets:
    print(f"ID: {t['id']} | Name: {t['name']}")
```

**Always check `availableTargets` before writing a report.** Program names are misleading. "Web.com Bug Bounty" only covers bluehost/hostgator/networksolutions, not web.com itself. YNAB lists `staging-api.bany.dev` and `staging-app.bany.dev` but NOT `app.ynab.com`.

## Common VRT Quick-Reference

| Finding Type | Likely VRT Path | Typical Priority |
|-------------|----------------|------------------|
| CORS misconfiguration | Server Security Misconfiguration > Unsafe CORS | P3-P4 |
| API key in response | Sensitive Data Exposure > Disclosure of Secrets > Intentionally Public, Sample or Invalid | P5 |
| Server header leak | Server Security Misconfiguration > Fingerprinting/Banner Disclosure | P5 |
| Stack trace exposure | Sensitive Data Exposure > Visible Detailed Error/Debug Page > Detailed Server Configuration | P4 |

## Real-World Example

Finding: Datadog RUM key in CSP + Heroku headers on staging-api.bany.dev (YNAB). VRT search with `keywords=['secret', 'disclosure', 'public']` found `Sensitive Data Exposure > Disclosure of Secrets > Intentionally Public, Sample or Invalid` (id=`intentionally_public_sample_or_invalid`, priority=5). The key starts with `pub` — the "Intentionally Public" variant is correct.