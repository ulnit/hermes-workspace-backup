# HackerOne API Authentication Guide

## Critical: Two Values Required

The H1 API Token settings page (https://hackerone.com/settings/api_token/edit) provides TWO values:

| Field | Role | Example |
|-------|------|---------|
| **Token Identifier** | Basic Auth username | `sean_tjw_pi` |
| **Token Value** | Basic Auth password | `bol5j4hq2RfpnZ3...` |

**Do NOT** treat the token value as a pre-combined credential or try to base64-decode it. Use both fields separately:

```bash
curl -u "IDENTIFIER:TOKEN_VALUE" \
  "https://api.hackerone.com/v1/hackers/me"
```

## Common Pitfall

The token value often contains `+` characters (base64-like) and ends with `=`. This leads to the incorrect assumption that it's already a base64-encoded `user:password` pair. It is NOT — it's just the password portion.

## IP Geo-Blocking

HackerOne API uses Cloudflare. Requests from Chinese IPs (`loc=CN` in `/cdn-cgi/trace`) may return 401 regardless of whether the credentials are valid. If ALL tokens (including previously-working ones) return 401:

1. Test from a non-Chinese IP
2. Use `curl -4 https://api.hackerone.com/cdn-cgi/trace` to confirm the IP country
3. If `loc=CN`, the API is geo-blocking authentication

## Token Formats

- Token Identifier: Usually the HackerOne username (e.g., `sean_tjw_pi`)
- Token Value: 44-character base64-like string with `+` and `=` padding
- Both formats are valid — tokens can be hex strings or base64 strings