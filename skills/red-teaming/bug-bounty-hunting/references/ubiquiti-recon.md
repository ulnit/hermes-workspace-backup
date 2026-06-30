# Ubiquiti Reconnaissance (May 2026)

Scope: `*.ui.com` + `*.ubnt.com`. No Cloudflare blocking. Architecture: React SPAs on S3+CloudFront, backend APIs on `*.svc.ui.com`.

## Public-Facing Services

| Domain | Tech | Status | Notes |
|--------|------|--------|-------|
| account.ui.com | S3+CloudFront | 200 | SSO, login/register. POST to /api blocked by CF (cachable-only) |
| store.ui.com | SPA | 307→/us/en | CSP reveals: ecomm.svc.ui.com, sso.ui.com, images.svc.ui.com, staging CDN |
| community.ui.com | SPA | 200 | Forum |
| design.ui.com | nginx | 200 | Design tool |
| ispdesign.ui.com | SPA (React) | 200 | ISP Design Center. Has registration via SSO. API at ispdesign.svc.ui.com (404 on all paths — routes through SSO) |
| drop.ui.com | CloudFront+S3 | 200 | UniFi Drive file sharing |
| id.ui.com | CloudFront | 302→account | Identity redirect |
| portal.ui.com | nginx | 200 | Portal |
| airlink.ubnt.com | nginx | 301→ispdesign | Redirects to ISP Design Center |

## Internal/SVC Services

| Domain | Tech | Status | Key Finding |
|--------|------|--------|-------------|
| **community.svc.ui.com** | Apollo GraphQL | 400 on GET | GQL endpoint discovered. Field suggestions enabled → schema enumerated (CWE-200). Report submitted 2026-05-29. CSRF protection active. |
| **unifi-hosting.svc.ui.com** | Gunicorn 19.8.1 | 200 | HAL+JSON API. `/api/` + `/api/users` accessible but return empty `_links`. Old Gunicorn (2019). |
| **megaphone.svc.ui.com** | Go? | 200→health only | Internal notification service. v0.21.1. Only `/health` endpoint found. |
| **elevation.svc.ui.com** | S3 | 200 on /r.json | **370KB JSON** — wireless link planning data. Publicly accessible. Not a vulnerability (public data for ISP Design tool). |
| **cloudaccess.svc.ui.com** | AWS API Gateway | 403 | Needs auth. |
| **account-cdn.stg.svc.ui.com** | S3+CloudFront | robots.txt 200, rest 403 | **Staging CDN exists** but heavily locked down. Only robots.txt accessible. |
| **ecomm.svc.ui.com** | — | 404 on all | E-commerce backend, no accessible endpoints. |
| **images.svc.ui.com** | — | 400 | Needs params. |
| **ispdesign.svc.ui.com** | nginx 1.23.3 + AWS ALB | 200 root, 404 API | Backend for ISP Design. CORS allows `airlink.ubnt.com`. API routes 404 — likely routed through SSO. |

## CSP-Discovered Internal Services

From store.ui.com CSP header:
- `ecomm.svc.ui.com` — e-commerce API
- `images.svc.ui.com` — image service
- `sso.ui.com` — single sign-on
- `megaphone.svc.ui.com` — notifications
- `account-cdn.svc.ui.com` + `account-cdn.stg.svc.ui.com` — CDN (prod + staging)
- `cdn.megaphone.svc.ui.com` — megaphone CDN
- `design.ui.com` — design tool CDN

## Attack Surface Summary

1. **Registration required for deeper testing** — ispdesign.ui.com has signup but is SPA (needs browser)
2. **Staging environment exists but locked** — account-cdn.stg.svc.ui.com
3. **Gunicorn 19.8.1** on unifi-hosting — check for known CVEs
4. **Apollo CSRF protection** — need mutation testing with proper content-type
5. **elevation data** — not a finding (public tool data)