# Checking Bug Bounty Report Status

How to check the status of submitted reports on both HackerOne and Bugcrowd.
Use this when the user asks "审核反馈如何" (how's the review feedback) or "报告状态" (report status).

## HackerOne

### Check Single Report

```bash
curl -s -u "api_username:api_token" \
  "https://api.hackerone.com/v1/hackers/reports/<REPORT_ID>" | python3 -m json.tool
```

**Key fields in response:**
- `data.attributes.state` — `new`, `triaged`, `needs-more-info`, `closed`, `resolved`
- `data.attributes.triaged_at` — null until triaged
- `data.attributes.bounty_awarded_at` — null until bounty paid
- `data.attributes.closed_at`
- `data.relationships.program.data.attributes.handle` — program slug
- `data.relationships.severity.data.attributes.rating` — self-assigned severity

**Username**: displayed on the API token settings page alongside the token — NOT your login username. Check `~/.hermes/.env` for `HACKERONE_API_TOKEN`.

### List All Reports

```bash
curl -s -u "api_username:api_token" \
  "https://api.hackerone.com/v1/hackers/me/reports" | python3 -m json.tool
```

## Bugcrowd Login Details (Okta OIDC)

The Bugcrowd login flow goes through Okta at `login.hackers.bugcrowd.com`. The full path:

1. GET `https://bugcrowd.com/user/sign_in` → redirects through identity.bugcrowd.com → Okta
2. GET Okta authorize URL → returns page with `stateToken` (~4255 chars, contains `\x2D` escapes)
3. POST to `https://login.hackers.bugcrowd.com/api/v1/authn` with JSON payload:
   ```json
   {"username": "...", "password": "...", "options": {"multiOptionalFactorEnroll": false, "warnBeforePasswordExpired": false}}
   ```
4. Response: `{"status": "MFA_REQUIRED", "stateToken": "...", "_embedded": {"factors": [{"factorType": "token:software:totp", "provider": "GOOGLE", "id": "uft..."}]}}`
5. State token is now ~42 chars (shortened). MFA factor ID is the Okta factor ID.

**Password handling**: special characters (`$`, `#`) require Python's `json.dumps()` — never bash string interpolation.

## Bugcrowd

Bugcrowd has no official Researcher API for submission status. Use cookie-based HTML scraping:

### Step 1: Get session cookies

From browser DevTools → Application → Cookies → bugcrowd.com, copy both:
- `_bugcrowd_session` (JWT)
- `_crowdcontrol_session_key` (Rails session)

### Step 2: Fetch submissions page

```bash
curl -s "https://bugcrowd.com/submissions" \
  -H "Cookie: _bugcrowd_session=<JWT>; _crowdcontrol_session_key=<KEY>" \
  -o /tmp/bc_subs.html
```

### Step 3: Parse embedded React props

The submissions page embeds all submission data in `data-react-props` HTML attributes with HTML entity encoding. **Must decode `&quot;` → `"` before parsing.**

```python
import re

with open('/tmp/bc_subs.html') as f:
    content = f.read()

# CRITICAL: decode HTML entities first — all JSON keys/values use &quot;
content = content.replace('&quot;', '"').replace('&amp;', '&')

# Extract by walking each substate block backward to find its reference_number
for m in re.finditer(r'"substate":"([^"]+)"', content):
    state = m.group(1)
    # Grab the block around this entry
    start = max(0, m.start() - 600)
    block = content[start:m.end() + 300]
    
    r = re.search(r'"reference_number":"([a-f0-9]{32})"', block)
    t = re.search(r'"title":"([^"]+)"', block)
    p = re.search(r'"program_name":"([^"]+)"', block)
    pr = re.search(r'"priority":(\d+)', block)
    
    ref = r.group(1)[:12] if r else "N/A"
    title = (t.group(1)[:70] if t else "N/A")
    prog = p.group(1) if p else "N/A"
    pri = pr.group(1) if pr else "?"
    
    print(f"{state} | P{pri} | {prog} | {title}")
    if r: print(f"  ref: {r.group(1)}")

# Totals
totals = re.findall(r'"totalHits":(\d+)', content)
pending = re.findall(r'"pending":(\d+)', content)
accepted = re.findall(r'"accepted":(\d+)', content)
rejected = re.findall(r'"rejected":(\d+)', content)
rewards = re.findall(r'"monetaryRewards":"([^"]+)"', content)

print(f"\nTotal: {totals[0] if totals else '?'} | "
      f"Pending: {pending[0] if pending else '?'} | "
      f"Accepted: {accepted[0] if accepted else '?'} | "
      f"Rejected: {rejected[0] if rejected else '?'} | "
      f"Rewards: {rewards[0] if rewards else '$0'}")
```

**Key fields per submission:**
- `reference_number` — unique ID (32-char hex, NO dashes — not a UUID)
- `substate` — `nue` (new/unread), `triaged`, `accepted`, `rejected`, `duplicate`, `informational`, `not_applicable`, `not_reproducible`
- `priority` — integer (1-4 = P1-P4, 5+ = P5/informational)
- `program_name` — program display name
- `engagement_name` — engagement/bounty name
- `submitted_at` — ISO 8601 timestamp
- `draft` — boolean, true = not yet submitted
- `submission_url` — relative URL for web UI

**Meta totals** (in the same React props block):
- `totalHits` — total submissions
- `pending`, `accepted`, `rejected`, `duplicate` — counts per state
- `draft` — unsubmitted drafts
- `transactionTotals.monetaryRewards` — total rewards earned (e.g., "$0")

### Note: No API available

Bugcrowd Researcher accounts have no REST/GraphQL API for submission data. The `/submissions` HTML page is the only reliable source. Cookies expire in hours — re-authenticate via browser when needed.