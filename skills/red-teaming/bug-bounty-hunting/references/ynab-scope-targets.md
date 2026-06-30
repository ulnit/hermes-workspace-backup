# YNAB Bugcrowd Scope & Findings

## Available Targets (from submission edit page)

| Target ID | Name |
|-----------|------|
| 2bb11c3a-... | staging-api.bany.dev |
| 692d8b99-... | staging-app.bany.dev |
| ed19c6f9-... | www.ynab.com |

**NOT in scope**: app.ynab.com, api.ynab.com

## Findings Submitted

### 1. Information Disclosure: Datadog RUM Key + Internal Staging Infrastructure (P5)
- **State**: INFORMATIONAL — No bounty (P5)
- Same as before.

### May 2026 Update: Account Gone, Castle Hard-Blocks
- Account `363698476@qq.com` no longer exists — `user_not_found` on login, password reset returns `email_not_allowed`
- Castle blocks ALL signups from Pi IP + VPN IP (`email_signup_not_allowed_castle`)
- Catalog API has 4 valid operations: `loginUser`, `signupUser`, `initiatePasswordReset`, `resetPassword`
- `resetPassword` discovered via operation_name fuzzing — expects `reset_password_token` param
- All API v1 endpoints need Bearer token
- OpenAPI spec at `/papi/open_api_spec.yaml` — 30 endpoints documented
- **Path forward**: manual user registration from clean browser required

### NOT Reportable
- CSRF missing on catalog API endpoints — YNAB uses token-based auth (no cookies) so CSRF has zero impact
- app.ynab.com findings — NOT in scope (only www.ynab.com is)

## Architecture Notes
- Rails on Heroku with Webpacker
- Cloudflare proxy (not blocking)
- **Catalog API** at `/api/v1/catalog` uses `operation_name` parameter (4 valid operations)
  - `loginUser` — email+password login (returns `user_not_found` for unknown accounts)
  - `signupUser` — email+password+agreement registration (blocked by Castle: `email_signup_not_allowed_castle`)
  - `initiatePasswordReset` — email-based password reset initiation (blocked by Castle: `email_not_allowed`)
  - `resetPassword` — requires `reset_password_token` + new password (UNDOCUMENTED — found via operation fuzzing May 2026)
- Staging database resets periodically — accounts from previous sessions may no longer exist
- Castle anti-fraud blocks all signups from non-residential IPs (VPN doesn't help)
- Staging uses internal `bany.dev` domain (YNAB's internal dev domain)
- Production app at app.ynab.com, marketing at www.ynab.com (Webflow)