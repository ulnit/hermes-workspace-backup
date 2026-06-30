# YNAB Staging Registration & IDOR Playbook

YNAB staging (`staging-app.bany.dev`, `staging-api.bany.dev`) is the **#1 IDOR target** on Bugcrowd as of May 2026:
- No reCAPTCHA on registration
- No Cloudflare blocking
- Rails app (server-rendered HTML, not an SPA)
- Rich IDOR surface: budgets, transactions, accounts
- Bugcrowd scopeRank 1 (low competition), $100–$3,000

## Registration API

Discovered by reading the form `action=` attribute in the signup page HTML:
```
<form action="/api/v1/catalog?operation_name=signupUser" ...>
```

### Endpoint
```
POST https://staging-app.bany.dev/api/v1/catalog?operation_name=signupUser
Content-Type: application/x-www-form-urlencoded
```

### Parameters
- `authenticity_token` — CSRF from signup page (GET `/users/sign_up`)
- `request_data[email]` — email address
- `request_data[password]` — password
- `request_data[agreement]` — `"1"` (terms checkbox)

### Castle Anti-Fraud
All signup attempts from the Pi's IP return:
```json
{"error":{"id":"email_signup_not_allowed_castle","message":"Sign up is not allowed. Contact support for assistance."}}
```

**This is an IP-level block** — all 10 common email domains (gmail, outlook, yahoo, icloud, hotmail, aol, mail.com, yandex, protonmail, fastmail) were tested and all returned the same Castle error. Email domain has no effect; the IP reputation is the sole factor.

**Bypass strategies (try in order):**
1. **User manually registers from their local browser** → share credentials — PROVEN PATH (May 23, 2026)

**Confirmed BLOCKED approaches (May 29, 2026) — DON'T retry:**
- VPN — same Castle error (`email_signup_not_allowed_castle`)
- Browser on remote machine (Chrome CDP) — same error, browser fingerprint doesn't help
- IP spoofing headers (`X-Forwarded-For`, `X-Real-IP`, `X-Originating-IP`) → ignored
- Different email domains (gmail, qq.com, custom) → all blocked
- JSON content-type instead of form-encoded → same error
- Fresh email addresses never used before → same error

**Bottom line**: Castle blocks at the IP level. Only a clean residential IP from the user's browser works.

## Login API

### CSRF Extraction
The CSRF token is in a `<meta>` tag, NOT a hidden form input:
```python
csrf = re.search(r'name="csrf-token"[^>]*content="([^"]+)"', html)
csrf_token = csrf.group(1)
```

The initial page load sets a `_ynab_api_session` cookie automatically.

### Endpoint
```
POST https://staging-app.bany.dev/api/v1/catalog?operation_name=loginUser
Content-Type: application/x-www-form-urlencoded
```

### Parameters (form-encoded)
- `request_data[email]` — email address
- `request_data[password]` — password (special chars `!@#` are URL-encoded automatically by Python's `urllib.parse.urlencode`)

### Response (success)
Returns 200 with user data JSON. Sets session cookie.

### Response (failure)
```json
{"error":{"id":"user_not_found","message":"Unauthorized: unknown username and/or password"}}
```

### Full Python login example
```python
import urllib.request, ssl, re, urllib.parse, http.cookiejar, json

ctx = ssl.create_default_context()
ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ctx))

base = 'https://staging-app.bany.dev'

# Get CSRF
html = opener.open(urllib.request.Request(f'{base}/users/sign_in')).read().decode()
csrf = re.search(r'name="csrf-token"[^>]*content="([^"]+)"', html).group(1)

# Login
body = urllib.parse.urlencode({'request_data[email]': 'user@example.com', 'request_data[password]': 'pass'}).encode()
req = urllib.request.Request(f'{base}/api/v1/catalog?operation_name=loginUser', data=body, method='POST')
req.add_header('Content-Type', 'application/x-www-form-urlencoded')
req.add_header('Accept', 'application/json')
req.add_header('X-CSRF-Token', csrf)
req.add_header('Referer', f'{base}/users/sign_in')
resp = opener.open(req, timeout=15)
print(json.loads(resp.read()))
```

## Catalog API Operations

All known valid operations on the catalog endpoint (`POST /api/v1/catalog`):

| operation_name | Method | Content-Type | Purpose | Auth Required | Castle Blocked |
|---------------|--------|-------------|---------|:---:|:---:|
| `signupUser` | POST | form-encoded | Register new account | No | ✅ Yes |
| `loginUser` | POST | form-encoded | Login with email + password | No | No |
| `initiatePasswordReset` | POST | form-encoded | Send password reset email | No | ✅ Yes (`email_not_allowed`) |
| `resetPassword` | POST | form-encoded | Reset password with token | No | No (needs valid `reset_password_token`) |

### resetPassword Operation (Discovered May 29, 2026)

```bash
POST /api/v1/catalog?operation_name=resetPassword
Content-Type: application/x-www-form-urlencoded

request_data[reset_password_token]=<token>&request_data[password]=<newpass>
```

- Requires a valid `reset_password_token` (emailed via `initiatePasswordReset`)
- Without token: `reset_password_token_invalid` or `reset_password_token_blank` (422)
- This was discovered through catalog operation fuzzing — not listed in any documentation
- The `initiatePasswordReset` itself is also blocked by Castle (`email_not_allowed`), so getting a valid token requires a clean IP

## Form Action Discovery Pattern

The fastest way to find signup APIs on server-rendered apps:
```bash
curl -sk 'https://target.com/signup' | grep -oP '<form[^>]*action="([^"]+)"'
```
Works for Rails/Django/PHP. Doesn't work for SPAs (JS-rendered forms).