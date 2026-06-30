# Dev.to API Publishing (Forem API)

Complete workflow for programmatic dev.to account setup and article publishing.

## Account Setup

### GitHub OAuth (recommended — bypasses email verification)
1. Navigate to https://dev.to/enter
2. Click "Continue with GitHub"
3. Login with GitHub credentials (username + password)
4. Handle 2FA if enabled (GitHub supports TOTP codes)
5. After OAuth completes, logged in and ready.

### Email Registration (curl)
```bash
RESP=$(curl -s -c /tmp/devto.txt "https://dev.to/enter?state=new-user")
CSRF=$(echo "$RESP" | grep -oP 'name="authenticity_token"[^>]*value="\K[^"]*' | head -1)

curl -s -X POST "https://dev.to/users" \
  -b /tmp/devto.txt -c /tmp/devto.txt \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "authenticity_token=$(python3 -c "import urllib.parse; print(urllib.parse.quote('${CSRF}'))")&user%5Bemail%5D=EMAIL&user%5Bpassword%5D=PASSWORD&user%5Bpassword_confirmation%5D=PASSWORD&user%5Busername%5D=USERNAME&user%5Bname%5D=NAME&commit=Sign+up"
```
Email registration requires email confirmation before login. Use GitHub OAuth to skip this.

## API Key Generation

Generate at `https://dev.to/settings/extensions` → "Generate API Key". One-click generation.

Or extract via browser console:
```javascript
document.getElementById('api').outerHTML.match(/ff-monospace">([A-Za-z0-9]{20,30})</)[1]
```

## Publishing Articles

**Endpoint**: `POST https://dev.to/api/articles`
**Headers**: `api-key: <KEY>`, `Content-Type: application/json`, `User-Agent: Mozilla/5.0 ...` (REQUIRED — without browser UA, returns 403 "Forbidden Bots")

**Python example**:
```python
import urllib.request, json

KEY = "your_api_key"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"

article = {"article": {"title": "...", "body_markdown": "...", "published": True, "tags": ["python"]}}
req = urllib.request.Request(
    "https://dev.to/api/articles",
    data=json.dumps(article).encode(),
    headers={"api-key": KEY, "Content-Type": "application/json", "User-Agent": UA},
    method="POST"
)
resp = urllib.request.urlopen(req, timeout=15)
result = json.loads(resp.read())
print(result["url"])  # https://dev.to/username/slug-id
```

## API Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/users/me` | GET | Verify auth, get user ID |
| `/api/articles` | POST | Publish article |
| `/api/articles/{id}` | PUT | Update article |
| `/api/articles/me` | GET | List my articles |
| `/api/articles/me/published` | GET | Published articles |
| `/api/articles/me/unpublished` | GET | Drafts |

## Critical Pitfalls

1. **API key expiration (confirmed June 2026)**: Dev.to API keys CAN expire. If `POST /api/articles` returns HTTP 401 `unauthorized`, the key is expired — regenerate at https://dev.to/settings/extensions. Cron jobs with hardcoded keys will also fail silently.

2. **Comments API disabled**: `POST /api/comments` and all reply endpoints return HTTP 404. Dev.to has fully disabled the comments write API. Reading comments (`GET /api/comments?a_id=N`) still works.

3. **Shell escaping**: Complex markdown (emojis, quotes, special chars) breaks when passed inline to `curl -d '...'`. Write JSON payload to a temp file and use `curl -d @file` instead.

4. **403 Forbidden Bots**: Always set a browser-like `User-Agent` header. The default Python urllib UA is blocked.

5. **4-tag maximum**: Dev.to enforces hard limit of 4 tags. Exceeding returns HTTP 422: `"Tag list exceed the maximum of 4 tags"`. Trim to exactly 4 or fewer.

6. **canonical_url MUST be unique**: Duplicate canonical URLs rejected with HTTP 422: `"Canonical url has already been taken"`. Either use unique URL per article or omit the field.

7. **Rate limit**: 3 articles per 30 seconds. After 3 posts: HTTP 429 `"Rate limit reached, try again in 30 seconds"`. Space batches with `sleep 32`.

8. **Pi connection timeouts**: On slow connections (Raspberry Pi), `execute_code` may time out on Dev.to API calls (>20s). Use `terminal()` with `curl` directly, set `--max-time 30`.

9. **Minimal articles publish faster**: 200-400 word articles respond in ~3s vs 15-20s for long ones. The Dev.to frontend truncates previews anyway.

10. **CSRF for web actions**: Rails CSRF protection requires `authenticity_token` from login page for any form POST.

11. **Email verification**: QQ邮箱 (qq.com) sometimes blocks dev.to confirmation emails.

## Content Strategy

- **Timing**: US morning hours (Beijing ~9pm-12am) gets better visibility
- **Series perform better**: Tag-related articles create reader retention
- **Store CTAs**: 2-3 natural references to product, not forced
- **Use 3-4 relevant tags**: spread across categories (language + tool + audience)
- **Markdown only**: `body_markdown` field, not HTML

## Debugging Publish Failures

```bash
curl -s -X POST https://dev.to/api/articles \
  -H 'Content-Type: application/json' \
  -H 'api-key: YOUR_KEY' \
  -d '{...}' | python3 -c "import sys,json; d=json.load(sys.stdin); print(d)"
```
The error object contains `error` (human-readable) and `status` (HTTP code) fields.