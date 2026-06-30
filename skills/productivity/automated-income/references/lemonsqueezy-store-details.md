# OmniMind Store — LemonSqueezy Reference

## Account
- Email: 306488334@qq.com
- Password: 123qwe!@#QWE
- Store name: OmniMind
- Store slug: uln
- Store URL: https://uln.lemonsqueezy.com
- Store ID: 391747
- Country: HK (Hong Kong)
- Plan: free
- API key: ~/.hermes/lemonsqueezy_api_key.txt (JWT, 1035 chars)

## Products Created
| Product | Price | Status | Checkout URL |
|---------|-------|--------|-------------|
| AI Agent Toolkit | $9.00 | Published | https://uln.lemonsqueezy.com/checkout/buy/0ce2371c-c75d-423c-b64d-685a00445048 |
| Bug Bounty Automation Kit | $15.00 | Published | (share from dashboard) |

## Login Flow
1. Navigate to https://auth.lemonsqueezy.com/login
2. Fill email: 306488334@qq.com
3. Fill password: 123qwe!@#QWE
4. Click Sign in
5. Redirected to https://app.lemonsqueezy.com/dashboard

## API Notes
- API is read-only for products (POST returns 405)
- Products created via browser dashboard only
- API key obtained from Settings → API → "Create API key"
- JWT token masking: use `$(cat file)` in terminal, not inline