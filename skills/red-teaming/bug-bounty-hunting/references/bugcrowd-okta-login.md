# Bugcrowd Okta OIDC Login (Automated Session Renewal)

When Bugcrowd session cookies expire (every few hours), use this automated Okta OIDC + MFA flow instead of asking the user to paste cookies from DevTools.

## Credentials

- Bugcrowd login: `363698476@qq.com`
- Password: stored in `/tmp/bc_pass.txt` (has special chars `$` and `#` — use Python `json.dumps()`)
- MFA: Google Authenticator TOTP (user provides 6-digit code when prompted)
- H1 API: username `sean_tjw_pi`, token in `~/.hermes/.env`

## Flow

```python
import urllib.request, ssl, json, re, http.cookiejar

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# Step 1: Get Okta auth page → extract stateToken
okta_url = "https://login.hackers.bugcrowd.com/oauth2/default/v1/authorize" \
    "?response_type=code&client_id=0oa20esd61y2ACBLf1d8" \
    "&scope=openid%20profile%20email%20offline_access" \
    "&state=BC_LOGIN&redirect_uri=https://identity.bugcrowd.com/login/oauth2/code/hacker" \
    "&nonce=NC"

req = urllib.request.Request(okta_url)
resp = urllib.request.urlopen(req, context=ctx, timeout=15)
html = resp.read().decode()
state_token = re.search(r'"stateToken"\s*:\s*"([^"]+)"', html).group(1)

# Step 2: POST authn with password
payload = json.dumps({
    "username": "363698476@qq.com",
    "password": open("/tmp/bc_pass.txt").read().strip(),
    "options": {"multiOptionalFactorEnroll": False, "warnBeforePasswordExpired": False}
}).encode()

req = urllib.request.Request(
    "https://login.hackers.bugcrowd.com/api/v1/authn",
    data=payload,
    headers={"Content-Type": "application/json", "Accept": "application/json"},
    method="POST"
)
resp = urllib.request.urlopen(req, context=ctx, timeout=15)
data = json.loads(resp.read())

# Step 3: If MFA_REQUIRED, ask user for TOTP code
if data["status"] == "MFA_REQUIRED":
    factor_id = data["_embedded"]["factors"][0]["id"]
    mfa_token = data["stateToken"]
    # STOP HERE — ask user for 6-digit code
    # code = "..."  # user provides
    # POST verify: /api/v1/authn/factors/{factor_id}/verify with {"stateToken": mfa_token, "passCode": code}
    # On SUCCESS: session_token = response["sessionToken"]

# Step 4: Exchange sessionToken for Bugcrowd cookies
# Navigate to Okta authorize URL with sessionToken param
# Follow redirects through Okta → identity.bugcrowd.com → bugcrowd.com
# Extract _bugcrowd_session and _crowdcontrol_session_key cookies
```

## Pitfalls

- MFA stateToken expires in ~1 minute — get the TOTP code BEFORE starting the flow, or re-run from Step 1
- Password special characters (`$`, `#`) break bash — ALWAYS use Python's `json.dumps()`
- The `_bugcrowd_session` JWT has ~1 hour lifetime
- Okta page returns `stateToken` in format `"stateToken":"eyJ6aX..."` — it may have `\x2D` escaped hyphens