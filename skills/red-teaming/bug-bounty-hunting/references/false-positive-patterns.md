# False Positive Patterns in Bug Bounty Recon

Quick-reference guide for distinguishing real findings from false positives during manual recon. These patterns were all encountered on Raspberry Pi + curl setups.

## Config.js / Token Leaks

| Signal | Verdict | Why |
|--------|---------|-----|
| `<script src="/_next/` in response | ❌ False positive | Next.js SPA catch-all — serving main app HTML for unknown path |
| `<!doctype html>` at start of config.js response | ❌ False positive | SPA catch-all returning HTML, not JS config |
| `Redirecting...` (from Vercel) | ❌ False positive | Vercel redirect to login, not a config leak |
| Response is raw JS with `window.SERVER_DATA = {...}` | ✅ Real finding | Actual config.js endpoint — check for tokens inside |
| `Content-Type: application/json` + token-like strings | ✅ Real finding | JSON config with potential credentials |

## CORS Misconfiguration

| Signal | Verdict | Why |
|--------|---------|-----|
| `Access-Control-Allow-Origin: *` on marketing homepage | ❌ Not a finding | Static public content — no authenticated data at risk |
| `age:` header > 86400 (1 day+) | ❌ Not a finding | Cached static content, not an API response |
| Response body contains `<html` + marketing text | ❌ Not a finding | Marketing page, not an API endpoint |
| `Access-Control-Allow-Origin: *` on API (`/api/v2/ping`) | ✅ Real finding | API endpoint with wildcard CORS — see BitGo case |
| `Access-Control-Allow-Credentials: false` | ✅ Well-configured | Explicitly disabling credentials — not a vulnerability |
| `Access-Control-Allow-Origin: *` + auth endpoints | ✅ Real finding | Authenticated endpoints should never have wildcard CORS |

### Real CORS finding example (BitGo)
```
curl -sI -X OPTIONS "https://app.bitgo.com/api/v2/ping" \
  -H "Origin: https://evil.com" \
  -H "Access-Control-Request-Method: POST"

# Response:
access-control-allow-origin: *
access-control-allow-headers: content-type, authorization, signature...
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS
```

### False CORS positive example (magic.link)
```
curl -skI "https://magic.link/" -H "Origin: https://evil.com"

# Response:
access-control-allow-origin: *
age: 2014841          # ← 23 days old! Cached static page
content-type: text/html; charset=utf-8
```

## Open Redirect (vulnscan.py)

| Signal | Verdict | Why |
|--------|---------|-----|
| HTTP 200, no `Location:` header | ❌ False positive | SPA reflecting the URL param in its own page |
| HTTP 301/302 with `Location:` to external domain | ✅ Real finding | Actual open redirect |
| All query params flagged on an SPA | ❌ False positive | SPA catch-all returning 200 for everything — vulnscan.py can't distinguish |

### Verification command
```bash
# Check if there's an actual redirect
curl -skI "https://target.com?q=https://evil.com" | grep -i "location:"
# If no Location header → false positive from SPA catch-all
```

## CSP Header Analysis

| Signal | Verdict | Why |
|--------|---------|-----|
| `report-uri ... dd-api-key=pub...` | ❌ Not a finding | Datadog RUM public key — `pub` prefix = client-side by design |
| S3 bucket names in CSP (`*.s3.amazonaws.com`) | ℹ️ Information only | Useful for recon but not a vulnerability |
| `api.rollbar.com` in connect-src | ℹ️ Information only | Indicates Rollbar usage — check for token in JS |
| `api.stripe.com` in connect-src | ℹ️ Information only | Standard payment integration — normal |
| Hardcoded credentials in CSP (`Authorization: Basic ...`) | ✅ Real finding | Rare but reportable — check base64 decode |

### Example: YNAB CSP (normal, not a finding)
```
report-uri https://browser-intake-datadoghq.com/api/v2/logs?dd-api-key=pub38e4fa6a7aacc9486a49bc8aa991fd48&...
```
The `dd-api-key=pub...` is a public Datadog RUM key — not a secret.

## SFCC / Demandware

| Signal | Verdict | Why |
|--------|---------|-----|
| `/ViewSiteImpex-Status` → HTTP 200 | ❌ False positive | Body is `AMLogin` template — auth still required |
| `/ViewApplication-DisplayWelcome` → HTTP 302 | ✅ Normal | Redirect to login — no access |
| Response body: `<!-- Template Name: application/AMLogin -->` | ❌ No access | SFCC login page, not admin access |

## SPA Catch-All (General)

Any modern SPA (Next.js, Vercel, Render, Create React App) serves the main app HTML as a fallback for ALL unknown paths. This means:

- `/.git/config` → HTTP 200 → ❌ Not exposed (it's the app HTML)
- `/.env` → HTTP 200 → ❌ Not exposed (it's the app HTML)
- `/admin` → HTTP 200 → ❌ Not an admin panel (it's the app HTML)

### Quick SPA detection
```bash
curl -skI "https://target.com/random-nonexistent-path-12345" | grep -i "content-type"
# text/html → SPA catch-all
# text/plain → real file (if code is 200)
```