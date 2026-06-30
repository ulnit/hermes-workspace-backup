# Target Selection Data

Field-tested target validation results. Use these to decide whether to invest time in a program.

## Validated Targets (Session: 2026-05-14)

| Target | Subdomains | Nuclei Templates | Requests | Findings | Verdict |
|--------|-----------|-----------------|----------|----------|---------|
| KAYAK (*.kayak.com) | 130 live (51 real) | 2,019 exposures/misconfig/vulns | 3,122+ | **0** | SKIP — well-defended, Cloudflare |
| Grammarly (12 subs) | 12 real | 2,019 exposures/misconfig/vulns | 23,858+ | **0** | SKIP — well-defended |
| Render (12 subs) | 12 real | ~2,000 exposures/misconfig | 7+ min at 89 concurrency | **0** | SKIP — well-defended |

## Validated Targets (Session: 2026-05-30)

| Target | Industry | Verdict | Notes |
|--------|----------|---------|-------|
| **Zendesk** ($100-$50K) | SaaS | SKIP | events subdomain nginx direct but only 301 redirect. All others CF proxy. CSP `default-src *` appears outdated. |
| **Optus** ($150-$5K) | Telecom | SKIP | **Akamai Bot Manager** detected (_abck + bm_sz cookies). All paths return "Access Denied". Hard block like PerimeterX. |
| **Just Eat Takeaway** ($100-$4.5K) | Hospitality | SKIP | All subdomains behind Cloudflare. 301 on all test paths (CF-level redirect). |
| **Ubiquiti** (ongoing) | Networking | CONTINUE | Deep recon: elevation.svc.ui.com (370KB public geo data), account-cdn.stg.svc.ui.com (staging CDN, robots.txt accessible), ispdesign.ui.com (SPA with registration, needs browser). Gunicorn 19.8.1 on unifi-hosting. P4-P5 info disclosure dominant; P3+ not yet found. |

### New Blocker: Akamai Bot Manager

Detected by `_abck` and `bm_sz` cookies in Set-Cookie headers. Enterprise-grade bot detection similar to PerimeterX. All paths return "Access Denied" HTML. Seen on: Optus (my.optus.com.au). **Abandon immediately** — same effort/reward ratio as PerimeterX.

## Pre-Scan Target Validation Heuristics

Run these checks BEFORE committing to a full scan:

```bash
# 1. Is the target accessible?
curl -sk --connect-timeout 5 -o /dev/null -w "%{http_code}" https://target.com
# 000 = blocked (need VPN), 403 = WAF (Cloudflare), 200/30x = proceed

# 2. Does it have a bug bounty program?
curl -sk --connect-timeout 5 "https://target.com/.well-known/security.txt" | grep -i "hackerone\|bugcrowd\|bounty"
# If no security.txt and no known program → skip

# 3. Is it a Next.js/SPA? (catch-all false positive risk)
curl -sk --connect-timeout 5 "https://target.com/__nonexistent_path_42a3f7" | grep -c "__NEXT_DATA__\|_next/static"
# > 0 → SPA catch-all, expect false positives on .git/.env checks

# 4. Quick subdomain count
curl -sk "https://crt.sh/?q=%25.target.com&output=json" | python3 -c "import json,sys; print(len(json.load(sys.stdin)))"
# < 10 → limited attack surface, may not be worth it
# > 100 → good, more chances of unmaintained subdomains
```

## Program Discovery Patterns

### security.txt → Program Mapping

| Company | security.txt Contact/Policy | Platform | Bounty? |
|---------|---------------------------|----------|---------|
| Asana | bugcrowd.com/asana | Bugcrowd | Yes |
| Render | hackerone.com/render | HackerOne | Likely |
| Vercel | mailto:responsible.disclosure@vercel.com | VDP only | No bounty |
| Linear | linear.app/security/vulnerability | VDP only | No bounty |
| Wise | wise.com/responsible-disclosure | VDP only | No bounty |
| Sentry | Private program (HackerOne) | Invite only | No access |

### GFW Accessibility Notes

- **HackerOne API** (`api.hackerone.com`): Blocked (404/401 on all endpoints)
- **Bugcrowd API** (`api.bugcrowd.com`): Blocked (404)
- **crt.sh**: Inconsistent, often blocked
- **Shodan** (`shodan.io`): Accessible (301)
- **dnsdumpster.com**: Accessible (200) but requires CSRF token
- **AlienVault OTX**: Usually accessible, good for subdomain discovery
- **urlscan.io API**: Usually accessible, good for subdomain discovery
- **gitHub / ghproxy.net**: GitHub blocked, ghproxy.net mirror works for downloads

## Raspberry Pi Performance Notes

- **Nuclei template load time**: 5-10 minutes for 5K+ templates on ARM
- **Concurrent scanning**: 40-90 connections possible at 30+ RPS
- **Memory usage**: ~400MB RSS for nuclei with 5K+ templates
- **CPU**: 20-40% during template compilation, 10-20% during scanning
- **Network**: Direct connection to major sites works (~50 RPS), VPN adds latency (~30 RPS)