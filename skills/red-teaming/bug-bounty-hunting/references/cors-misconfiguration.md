# CORS Misconfiguration Detection

## Quick Check

```bash
# 1. Test CORS on authenticated endpoint
curl -sI -X OPTIONS "https://api.TARGET.com/v1/protected" \
  -H "Origin: https://evil.com" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: authorization,content-type" 2>&1 | grep -i "access-control"

# 2. Verify wildcard on ALL endpoints (not just public ones)
for path in "/ping" "/user" "/wallet" "/admin"; do
  cors=$(curl -sI -X OPTIONS "https://api.TARGET.com$path" \
    -H "Origin: https://evil.com" | grep "access-control-allow-origin")
  echo "$path → $cors"
done
```

## What's Reportable

| Finding | Severity | Condition |
|---------|----------|-----------|
| `Access-Control-Allow-Origin: *` on authenticated endpoints | Medium | CORS `*` + endpoints requiring auth |
| `Access-Control-Allow-Origin: *` + `Allow-Credentials: true` | High | Cookies sent cross-origin |
| Reflected `Origin` in `Allow-Origin` header | Medium | Any origin accepted dynamically |
| Preflight reveals auth header names | Info | Headers like `signature, timestamp, hmac` exposed |

## Real-World Example: BitGo API

BitGo (`app.bitgo.com`) returned `Access-Control-Allow-Origin: *` on ALL endpoints:

```
/api/v2/ping              → CORS * (public)
/api/v2/btc/wallet        → CORS * (authenticated!)
/api/v2/eth/wallet        → CORS * (authenticated!)
/api/v2/enterprise        → CORS * (authenticated!)
/api/v2/market/latest     → CORS * (public)
```

Preflight (OPTIONS) also confirmed:
```
access-control-allow-origin: *
access-control-allow-headers: content-type, authorization, signature, timestamp, auth-timestamp, bitgo-auth-version, hmac
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS
```

The preflight exposed the complete set of authentication header names (`signature, timestamp, auth-timestamp, bitgo-auth-version, hmac`), which aids attackers in understanding the API auth scheme.

### Report Structure

- **VRT Category**: Server Security Misconfiguration → Unsafe Cross-Origin Resource Sharing
- **Severity**: Medium (CORS * on authed endpoints, header-based auth limits cookie risk)
- **Target framing**: Frame as affecting mobile apps that communicate with the API backend

### Bugcrowd VRT Validation Pitfall

The `unsafe_cross_origin_resource_sharing` VRT subcategory may be **disabled** per-program (priority: null in the vrtOptions). If the API rejects it, either:
1. Let the user manually select the VRT in the web UI (submit without `vrt_id` field)
2. Try alternative VRTs: `sensitive_information_disclosure` or `server_security_misconfiguration`

## Extended CORS Detection Patterns

### Pattern 1: Wildcard on Main Site (Internet Brands — Nolo, WebMD)

```bash
curl -skI https://www.nolo.com/ -H "Origin: https://evil.com" | grep -i "access-control"
curl -skI https://www.webmd.com/ -H "Origin: https://evil.com" | grep -i "access-control"
```

Nolo returned wildcard `*` with ALL HTTP methods and the `Authorization` header:
```
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET,PUT,POST,DELETE,PATCH,OPTIONS
Access-Control-Allow-Headers: Origin, X-Requested-With, Content-Type, Accept, Authorization
```

**Reportable because:** CORS `*` + Authorization header + write methods (PUT, DELETE, PATCH) means any website can make authenticated write requests and read responses. Even without `Access-Control-Allow-Credentials: true`, token-based auth (Bearer tokens) is bypassable since `Authorization` is explicitly allowed.

**Corporate parent pattern:** When the parent company's main domain is Cloudflare-blocked, check sub-brands. Internet Brands (parent) → Nolo, WebMD, Martindale all had different CF configurations. Nolo and WebMD were accessible and both had CORS `*`.

### Pattern 2: Origin Reflection + Information Disclosure (Azure Blob Storage SPAs)

**Affected infrastructure**: Multi-brand SPAs served from Azure Blob Storage behind CloudFront. Common in web hosting companies (Newfold Digital, Endurance International Group) that deploy the same SPA across 50+ brand domains.

```bash
curl -skI https://app.bluehost.com/ -H "Origin: https://attacker.com" | grep -i "access-control"
# Access-Control-Allow-Origin: https://attacker.com  ← REFLECTED
curl -skI https://app.bluehost.com/ -H "Origin: null" | grep -i "access-control"
# Access-Control-Allow-Origin: null  ← Even null origin reflected!
```

The server dynamically reflects ANY Origin header value — including `null`, subdomain-spoofing origins like `https://bluehost.com.evil.com`, and arbitrary domains. The Azure blob storage origin CORS policy is set to pass through the requesting origin.

**CRITICAL — app-config.js information disclosure**: Since CORS allows cross-origin reading, configuration files become accessible to any website's JavaScript. The Newfold Digital SPA pattern uses per-micro-frontend `app-config.js` files that expose:

```bash
# Accessible cross-origin (32KB each, no auth required):
curl -sk -H "Origin: https://evil.com" \
  "https://app.bluehost.com/bookings-scheduler/8103/app-config.js"
```

**Typical exposed data in app-config.js:**
- **Third-party API keys**: `raygun: "i8/IDmP3kv2goEraVqSmxg=="`, `adspends_facebook_app_id: "1666007117125512"`
- **Full API gateway architecture**: 12+ microservice endpoints on `app-gateway.bluehost.com` (accounts, auth, broadcasting, business, control-panel, data, email-marketing, express-editor, marketing-automation, nps, sites, wordpress)
- **30+ internal subdomains**: login, my, my-lite, cp-checkout, cp-api-crm, cp-api-login, editor, signup, preview, helpchat, smart-blog, social-composer, st-edit, st-onboarding, ref, kb, mail
- **XSRF token configuration**: endpoint `/v1.0/session/preauth`, site name `accounts_api`, header name `X-CSRF-TOKEN`
- **Environment metadata**: `_env: "prod"`, `_brand: "bluehost"`, `_partnerId: 101`
- **Full SPA source code**: `main.bundle.js` (1.6MB) also cross-origin readable

**Cross-brand comparison — always test each brand individually:**

| Brand | Domain | CORS | App-config |
|-------|--------|------|------------|
| Bluehost | app.bluehost.com | 🔴 Origin reflection | Exposed |
| HostGator | app.hostgator.com | ✅ No CORS | — |
| NetworkSolutions | app.networksolutions.com | ✅ No CORS | — |
| Register.com | app.register.com | ✅ No CORS | — |
| Web.com | app.web.com | ✅ No CORS | — |

**Azure blob indicators** (no `Access-Control-Allow-Credentials`):
- `x-ms-blob-type: BlockBlob` header on responses
- `x-end-point: https://frontendprod.blob.core.windows.net/...` (origin host)
- CORS headers are set at the Azure storage account level and cached by CloudFront
- `cf-cache-status: HIT` with multi-day age is common — even cached responses carry CORS headers

**Discovery path**: `import-map.json` → micro-frontend paths → `app-config.js` → secrets. The import map lists every micro-frontend and its bundle path; appending `/app-config.js` to each path often finds configuration files with sensitive data.

**Impact assessment**: No `Allow-Credentials` → authenticated cookie-based attacks are blocked. But public configuration data is still readable cross-origin, providing extensive reconnaissance material for further attacks. Combined with API key exposure, the finding is reportable at P4 level. Even though these files ARE publicly accessible without CORS (direct URL access), CORS enables browser-based attacks: a phishing page on `evil.com` can read the full 1.6MB SPA source code and all configuration via JavaScript, enabling client-side exploitation that would otherwise require server-side proxying.

### Pattern 3: Static Docs CORS (docs.rapyd.net)

```bash
curl -skI https://docs.rapyd.net/ -H "Origin: https://evil.com" | grep -i "access-control"
# Access-Control-Allow-Origin: *
# Access-Control-Expose-Headers: *
```

S3-hosted docs sites sometimes have CORS `*` with `expose-headers: *` (exposes ALL response headers to cross-origin JS). **Low severity** — only report if combined with other issues, since the data exposed is intentionally public documentation.

### Batch CORS Scan Pattern

After subdomain enumeration, batch-test ALL accessible subdomains for CORS:

```bash
for host in app.target.com api.target.com www.target.com docs.target.com; do
  cors=$(curl -skI --connect-timeout 3 --max-time 4 "https://$host/" \
    -H "Origin: https://evil.com" 2>/dev/null | grep -i "access-control-allow-origin" | tr -d '\r\n')
  [ -n "$cors" ] && echo "🎯 $host: $cors"
done
```

This catches CORS across the entire subdomain surface in one pass. Run after subdomain enumeration and before detailed per-subdomain recon.