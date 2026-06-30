# Bugcrowd Session Cookie Quick-Start

The fastest way to get Bugcrowd access: the user provides cookies directly from DevTools.

## What the user needs to do

1. Login to https://bugcrowd.com/user/sign_in in a browser
2. F12 → Application → Cookies → `bugcrowd.com`
3. Copy TWO cookie values:
   - `_bugcrowd_session` — the long JWT (starts with `eyJra...`)
   - `_crowdcontrol_session_key` — the Rails session (base64 with `--` suffix)
4. Paste both to the agent

## What the agent does

**Cookie file storage** (`~/bbtools/bc_cookies.txt`):
```
_bugcrowd_session=<JWT>; _crowdcontrol_session_key=<KEY>
```
One line, semicolon-separated. The agent reads this file on each session start.

**Using cookies in Python:**
```python
with open('/home/sean/bbtools/bc_cookies.txt') as f:
    cookies = f.read().strip()

req = urllib.request.Request('https://bugcrowd.com/engagements.json')
req.add_header('Cookie', cookies)
```

**Using cookies in bash:**
```bash
COOKIES=$(cat ~/bbtools/bc_cookies.txt)
curl -s -H "Cookie: $COOKIES" "https://bugcrowd.com/engagements.json"
```

The `bc.py` script at `red-teaming/bug-bounty-hunting/scripts/bc.py` handles all API calls.

## Okta Login (fallback)

If 2FA is needed or the cookie expires, the Okta OIDC flow requires the user to intercept each step. The `_bugcrowd_session` JWT typically has a ~1-hour lifetime. Password special characters (`$`, `#`) break bash string handling — always use Python's `json.dumps()` or write the payload to a file with `-d @file` for Okta API calls.

## Cookie expiration

Sessions are short-lived (hours). When expired, the `/programs` page redirects to an Okta splash. The user must re-authenticate in a browser and provide fresh cookies.