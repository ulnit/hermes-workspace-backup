# Bugcrowd Program Catalog by scopeRank

Snapshot from `/engagements.json?limit=200` on 2026-05-16. `scopeRank` (1-4, lower = less competition) is the best predictor of researcher attention.

## HackerOne Notable Programs

| Program | Industry | Notes |
|---------|----------|-------|
| **Ubiquiti Inc. (ui)** | Networking Hardware | ✅ BEST TARGET. Scope: *.ui.com + *.ubnt.com. No CF blocking. Architecture: React SPAs on S3+CloudFront, backend APIs on *.svc.ui.com / *.ui.direct. 12 subdomains discovered. community.svc.ui.com Apollo GraphQL — field suggestions enabled, full schema enumerated unauthenticated. Report submitted 2026-05-29 (P4-Medium). Internal services: megaphone.svc.ui.com (/health → v0.21.1), unifi-hosting.svc.ui.com (Gunicorn 19.8.1, HAL API with /api/users), cloudaccess.svc.ui.com (AWS API Gateway, auth required). Key finding: GraphQL field suggestion technique — see references/graphql-field-suggestion.md. |

## Rank 1 (Lowest Competition)

| Program | Industry | Notes |
|---------|----------|-------|
| BitGo Mobile Apps | Finance | Submitted ed4550ef (CORS). Awaiting triage. |
| Fireblocks Web | Computer Software | ⛔ Geoblocked — all subdomains timeout even with VPN. Skip. |
| HostGator LATAM | Technology | Part of Newfold Digital. Check legacy infra patterns. |
| Magic Labs | Computer Software | ⛔ Well-defended — Next.js/Vercel SPA, Cloudflare on API. CORS `*` on marketing only. Skip. |
| Moovit | Utilities | ❌ NOT on Bugcrowd — bugcrowd.com/moovit → 404, no security.txt. WordPress on WP Engine with accessible REST API but can't submit reports. Skip. |
| OneTrust | Computer Software | ⛔ `pentest-app` + `uat` subdomains require Bearer auth on all paths (OAuth2 Angular SPA). Salesforce on `my.*`. Well-defended. |
| Safety Bug Bounty | Computer Software | ⛔ Unreachable — .gov domain, crt.sh returns 0 subs. Skip. |
| SnapNames | Technology | Submitted 65fdbd2d (subdomain takeover). Awaiting triage. |
| Web.com | Technology | Submitted 3 reports. Scope ONLY: bluehost.com, networksolutions.com, hostgator.com. webmail.web.com and portal.web.com are OUT OF SCOPE. |
| YNAB | Finance | ✅ Submitted P5 info disclosure. **May 29 update**: account 363698476@qq.com no longer exists on staging. Castle blocks ALL signup from Pi/VPN IP. Catalog API has 4 operations: loginUser, signupUser, initiatePasswordReset, resetPassword. **UNLESS user manually registers from clean browser, YNAB is blocked.** Staging OpenAPI spec at /papi/open_api_spec.yaml (30 endpoints, all need Bearer token). |

## Rank 2

| Program | Industry | Notes |
|---------|----------|-------|
| Bitso | Finance | ⛔ Geoblocked — all timeouts. Skip. |
| Blockchain.com | Technology | ⛔ Cloudflare JS challenge (`cf-mitigated: challenge`). Skip. |
| Zendesk | Computer Software | ✅ Accessible (CF proxy, NOT blocking). CSP: `default-src *` — unusually permissive. All subdomains (www, support, developer, help, blog, connect, events) return 200. events.zendesk.com uses nginx only (no CF). $100-$50K. |

## Rank 3

| Program | Industry | Notes |
|---------|----------|-------|
| Internet Brands Public | Technology | Submitted 8644d879 (Nolo CORS). |
| Luno | Finance | Crypto exchange — likely geoblocked. |

## Rank 4 (Most Competition)

| Program | Industry | Notes |
|---------|----------|-------|
| Chime | Finance | Heavily hunted — skip. |
| City of Vienna | Government | Legacy infra potential. Worth checking. |
| Just Eat Takeaway | Hospitality | Legacy infra potential. Worth checking. |
| Okta | Cloud | Heavily hunted — skip. |
| Optus | Technology | ✅ ACCESSIBLE (Apache, NO Cloudflare). Australian telecom. $150-$5K. Worth checking. |
| Rapyd | Finance | docs.rapyd.net has CORS `*` but static S3 doc site — false positive. |
| Under Armour | Retail | SFCC/Demandware pattern — checked, no findings. |
| Verisign | Technology | ✅ ACCESSIBLE (Apache, NO Cloudflare). webwhois.verisign.com is Java/JSP app with JSESSIONID hostname leak. Multiple JSON data endpoints open. Bugcrowd program at bugcrowd.com/engagements/verisign. $100-$10K. |
| eToro | Finance | ✅ Accessible (CF proxy, NOT blocking). Trading platform, $100-$15K. |

## Key Takeaways

1. **R1 doesn't mean vulnerable.** OneTrust, Magic Labs, Fireblocks were all R1 but well-defended.
2. **Non-tech R4 can be easier than fintech R1.** Just Eat Takeaway and City of Vienna likely have legacy infra that crypto startups don't.
3. **Web hosting companies (Web.com/HostGator/SnapNames) are the sweet spot** — R1 AND legacy infra AND multi-brand surface area.
4. **Check the submission edit page's `availableTargets`** before writing any report. Program name ≠ scope.