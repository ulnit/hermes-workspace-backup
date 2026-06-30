# Juejin API Exploration Notes

## Endpoints Tested

### SMS Send
```bash
# All return "非法应用" (error_code=22) without proper browser session
curl -X POST 'https://api.juejin.cn/passport/v1/send_sms' \
  -H 'Content-Type: application/json' \
  -d '{"mobile":"13787015298","area_code":"86"}'

# Also tried:
# /user_api/v1/sms/send → "请求路由不存在"
# /passport_api/v1/sms/send → empty response
# /growth_api/v1/sms/send → "请求路由不存在"
```

### OAuth URL
```bash
curl 'https://api.juejin.cn/passport/v1/get_oauth_url?auth_mode=github'
# → "非法应用" (error_code=22)
```

### GitHub OAuth flow
- Client ID: `60483ab971aa5416e000`
- Redirect URI: `https://juejin.cn/passport/auth/login_success`
- Scope: `user:email`
- GitHub OAuth authorizations API (`/authorizations/clients/:client_id`) → 404 (deprecated)

### Captcha iframe URL pattern
```
https://rmc.bytedance.com/verifycenter/captcha/v2
  ?from=iframe
  &fp=verify_...
  &env=%7B%22screen%22...%7D
  &aid=2608
  &scene_level=p2
  &host=%2F%2Fverify.zijieapi.com
  &lang=zh
  &verify_data=%7B%22code%22%3A%2210000%22%2C%22type%22%3A%22verify%22%2C%22subtype%22%3A%22slide%22...
```

### Required browser cookies for API access
```
passport_csrf_token=<32-char hex>
passport_csrf_token_default=<same>
s_v_web_id=verify_...
```
Even with these cookies, direct API calls return "非法应用" — likely requires additional signature header.

## Browser session details
- User-Agent: Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36
- The captcha appears as a cross-origin iframe from rmc.bytedance.com
- Captcha type: slide (滑块验证)
- verify_event: tt_send_sms_login