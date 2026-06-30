# HackerOne API Authentication Reference

## Token Format

H1 API uses **HTTP Basic Authentication** with two distinct values from the API token page:

| Field | Source | Used As |
|-------|--------|---------|
| **Token Identifier** | `hackerone.com/settings/api_token/edit` → "Identifier" field | Basic Auth **username** |
| **Token Value** | Same page → "Token" field (shown once!) | Basic Auth **password** |

The Identifier is NOT the same as the profile username. The user must explicitly read the Identifier from the API token settings page.

## Working Curl Command

```bash
curl -u "IDENTIFIER:TOKEN_VALUE" \
  https://api.hackerone.com/v1/hackers/me
```

## H1 Token Types — Know What Was Copied

H1 has several token/credential formats, and copying the wrong one causes silent 401:

### 1. BASE64 OF `identifier:value` (old combined format)
- Example: `SWRlbnRpZmllcjpUb2tlblZhbHVl` (decodes to `identifier:token_value`)
- 44 chars, ends with `=`, contains `+`
- This is the full credential ALREADY base64-encoded
- Use as: `Authorization: Basic <this_exact_string>` (do NOT re-encode)
- **Pitfall**: If you decode it and try to use the parts separately, the username portion will include binary garbage if it wasn't actually `identifier:value` format

### 2. RAW TOKEN VALUE (what most users copy)
- Example: `bol5j4hq2RfpnZ3r8a6d6Hen7E+xeGnKHzsxGkkbFqA=`
- Also 44 chars, ends with `=`, contains `+`
- This requires the SEPARATE Identifier as username
- Use as: `curl -u "identifier:this_value"`

### 3. SESSION COOKIE (from browser DevTools — NOT an API token)
- Format: `__Host-session=...` or `h1_session=...`
- Does NOT work for API calls (GraphQL returns `"me": null`, REST returns 401/404)

## Token Character Issues

H1 token values contain `+` characters which are valid in base64. These characters cause problems in certain contexts:

### Token Masking System Interference
Hermes's token masking system detects and mangles any code containing the token string. The `+` character in tokens like `zfaZ2+DNOt...` triggers the masking system, which then:
- Breaks `f.read().strip()` → `f.read...` (syntax error)
- Breaks bash `$(cat file)` → syntax error
- Corrupts Python string literals containing the token

### Workarounds
1. **Write token to file first** (via terminal with no Python parsing), then read in execute_code
2. **Use execute_code** with careful byte-reading: `fh.read()` without `.strip()`, manual newline removal
3. **Pipe directly in curl** without shell variables: `curl -u "user:$(cat file)"`
4. **Avoid variable assignment**: `TOKEN=$(cat file)` often triggers the masking system — pipe instead

## Full Debugging Checklist (1 → 8, in order)

When H1 API returns 401:

1. ☐ **Verify token is active**: Go to hackerone.com/settings/api_token/edit. Must show "You have an active API token."
2. ☐ **Get BOTH Identifier and Value**: The page shows TWO fields. The Identifier is NOT the profile username — it's specific to the API token.
3. ☐ **Test from user's own PC**: `curl -u "IDENTIFIER:VALUE" https://api.hackerone.com/v1/hackers/me`. If this also returns 401, the token itself is bad (regenerate).
4. ☐ **Check IP location**: `curl https://api.hackerone.com/cdn-cgi/trace | grep loc`. If `loc=CN`, try with VPN.
5. ☐ **Try VPN**: Enable OpenVPN and route through `--interface tun0`. Check CF trace shows `loc=US`.
6. ☐ **Check account tier**: H1 docs say API tokens require "Professional, Community, or Enterprise edition" — free accounts may not have API access.
7. ☐ **Regenerate token**: Revoke old → generate new → copy BOTH Identifier and Value immediately (Value shows only once).
8. ☐ **Wait for propagation**: New tokens may need 5-10 minutes to sync across Cloudflare edge nodes.

## API Endpoints

| Endpoint | Method | Auth Required | Notes |
|----------|--------|--------------|-------|
| `/v1/hackers/me` | GET | ✅ | User profile |
| `/v1/hackers/me/reports` | GET | ✅ | Report list |
| `/v1/hackers/me/earnings` | GET | ✅ | Total earnings |
| `/v1/hackers/reports/{id}` | GET | ✅ | Single report |
| `hackerone.com/graphql` | POST | ✅ (cookie) | GraphQL — needs `__Host-session` cookie |

## GraphQL Note

GraphQL endpoint uses session cookie auth, NOT API token. If `__Host-session` cookie is required:
```python
headers = {"Cookie": "__Host-session=<session_cookie>"}
# POST to hackerone.com/graphql with JSON body
```

But session cookies expire and can't be generated programmatically — API token is the reliable path.

## Rate Limiting

H1 returns HTTP 429 for rate-limited requests. Default limits for hacker API: not publicly documented, but errors include a `Retry-After` header when limits are hit.

## Anti-Patterns

- ❌ Using profile username (`sean_tjw_pi`) as Identifier — it might differ
- ❌ Using the Token Value alone without Identifier in Basic Auth
- ❌ Bearer auth — H1 only supports Basic, not Bearer
- ❌ `X-API-Token` or `X-HackerOne-Token` custom headers — not supported
- ❌ GraphQL session cookies for REST API calls
- ❌ Copying the combined base64 string and using it as the password — must extract Identifier separately