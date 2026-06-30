# Submission Outcomes — Real-World Calibration

Complete record of which finding types get accepted vs rejected on Bugcrowd and HackerOne.
Consult this BEFORE choosing a vulnerability type to pursue.

**As of 2026-05-29: 9 submitted, 0 accepted, $0 bounty.**

---

## HackerOne

| ID | Program | Finding | State | Reason |
|----|---------|---------|-------|--------|
| #3736780 | Greenhouse | Rollbar token in config.js | DUPLICATE | #3523633 — client-side tokens are public by design |

---

## Bugcrowd

| Ref | Program | Finding | VRT | State | Reason |
|-----|---------|---------|-----|-------|--------|
| `ed4550ef` | BitGo | CORS wildcard on mobile API | P5 | REJECTED | not_applicable |
| `f801bfc6` | Jarvis (Newfold) | Stack trace on API gateway | P4 | REJECTED | not_applicable |
| `65fdbd2d` | Aftermarket | Subdomain takeover (SnapNames S3) | P3 | REJECTED | not_reproducible |
| `8644d879` | Internet Brands | CORS misconfiguration (Nolo) | P? | REJECTED | not_reproducible |
| `02911a07` | YNAB | Datadog RUM key + staging infra | P5 | INFORMATIONAL | No bounty — P5 |
| `fef89df1` | Jarvis (Newfold) | Apache 2.2.3 EOL + TRACE | P5 | INFORMATIONAL | No bounty — P5 |
| `2a092b0b` | Verisign | JSESSIONID hostname + SAML SSO | P5 | PENDING | `nue` state |
| `—` | Ubiquiti | GraphQL field-suggestion schema enum | P4 | PENDING | community.svc.ui.com — submitted 2026-05-29 |

## HackerOne

| ID | Program | Finding | State | Reason |
|----|---------|---------|-------|--------|
| #3736780 | Greenhouse | Rollbar token in config.js | DUPLICATE | #3523633 — client-side tokens are public by design |
| (pending) | Ubiquiti Inc. | GraphQL field suggestion — full schema enumeration | PENDING | Submitted 2026-05-29, Medium/P4, CWE-200 |
| — | Ubiquiti | GraphQL field-suggestion schema enumeration on community.svc.ui.com | P4 | PENDING | Report at ~/bbtools/reports/ubiquiti-graphql-schema-enum.md. H1 API token read-only — needs manual submission via browser. |

---

## Pattern Summary

| Pattern | Reports | Outcome | Submit Again? |
|---------|---------|---------|:---:|
| CORS misconfiguration | 2 | both rejected | ❌ |
| Stack trace exposure | 1 | rejected | ❌ |
| Subdomain takeover | 1 | rejected | ❌ |
| EOL server software | 1 | informational | ❌ |
| Info-disclosure | 2 | informational + pending | ❌ |
| Config.js token | 1 | duplicate | ❌ |

**Key lesson**: P4-P5 info-disclosure and config issues do NOT earn bounties. The only path to money is higher-impact findings (XSS, SSRF, IDOR, auth bypass, SQLi).