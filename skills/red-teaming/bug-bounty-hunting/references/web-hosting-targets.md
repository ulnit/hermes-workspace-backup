# Web Hosting / Domain Registrar Target Class

Companies whose core business involves managing domains, hosting, and web infrastructure present a unique and consistently productive attack surface for bug bounty hunting. They are a distinct class of target worth prioritizing.

## Why They Work

1. **Infrastructure diversity** — They operate across dozens of brands and sub-brands, each with different server configurations, tech stacks, and security postures.
2. **Legacy services** — Webmail, cPanel, billing portals, and domain management tools often run on outdated software because they "still work."
3. **Multi-brand CSP** — Content-Security-Policy headers on one brand often reveal the full corporate infrastructure (50+ sibling domains).
4. **Low researcher competition** — On Bugcrowd, these programs typically have `scopeRank: 1` and pay "Points" as minimum reward, driving away bounty hunters who chase $10K+ payouts.

## Case Study: Newfold Digital (web.com, HostGator, Bluehost, Register.com, NetworkSolutions)

**Bugcrowd programs**: `web.com` (Points-$3,000), `HostGator LATAM` (Points-$2,500), `SnapNames` (Points-$2,000)
**scopeRank**: All rank 1 — least competition on the platform

### Subdomain Discovery (crt.sh blocked from Pi)

Manual brute-force revealed 7 accessible subdomains for web.com:

| Subdomain | Server | Finding |
|-----------|--------|---------|
| `app.web.com` | Cloudflare + Azure CDN | import-map.json (155 entries), BlobNotFound on config.js |
| `my.web.com` | nginx | Redirects to bitly.com (branded short domain) |
| `portal.web.com` | IIS/ASP.NET | Login.aspx with VIEWSTATE, trace.axd endpoint (302→login) |
| `webmail.web.com` | Apache/2.2.3 (Red Hat) | EOL server (2006-2010 era), TRACE enabled, SquirrelMail (decommissioned) |
| `billing.web.com` | — | 301 redirect |
| `support.web.com` | Microsoft-IIS/10.0 | Operational support portal |
| `status.web.com` | Cloudflare | 403 blocked |

### Cross-Brand Infrastructure (via CSP)

`app.hostgator.com` CSP exposed 50+ Newfold Digital domains in `frame-ancestors`:
```
*.bluehost.com *.hostgator.com *.web.com *.networksolutions.com 
*.register.com *.domain.com *.bigrock.in *.hostmonster.com 
*.justhost.com *.ipage.com *.dotster.com *.homestead.com ...
```

The same SPA control panel (`app-control-panel`) is deployed identically across all brands, served from Azure CDN with `assets.mywebsitebuilder.com`.

### SnapNames: 11 Subdomains via crt.sh

SnapNames (domain auction/sales platform) had 11 subdomains including:
- `ote.snapnames.com` — Order Test Environment (CF-blocked, but robots.txt accessible revealing internal paths)
- `rdap.snapnames.com` — Registration Data Access Protocol endpoint
- `update.snapnames.com` — AmazonS3 + CloudFront, returning 404 (CDN origin error)
- `resale.snapnames.com`, `domains.snapnames.com`, `snapper.snapnames.com`

## Methodology for This Target Class

1. **Enumerate aggressively** — crt.sh may be blocked; use manual brute-force with all common names. Try `{sub}.com` and `{sub}.{brand}.com` variants.

2. **Probe each subdomain individually** — Don't batch-scan. Each subdomain runs different server software. web.com alone had 6 distinct server configurations across 7 subdomains.

3. **Check CSP on any accessible subdomain** — Hosting companies' CSP headers are goldmines. Look for `frame-ancestors` or `connect-src` that list sibling brands.

4. **Look for these specific assets:**
   - `/webmail` or `webmail.{domain}` — often runs legacy software
   - `/cpanel`, `/whm` — hosting control panels
   - `portal.{domain}` — customer/admin portals (often ASP.NET or Java)
   - `app.{domain}` — SPA customer dashboard
   - `ote.{domain}`, `dev.{domain}`, `staging.{domain}` — test environments

5. **Target the OLDEST servers first** — Apache 2.2.x, IIS 6/7, PHP 5.x. These are guaranteed to have known CVEs and are valid bug bounty findings even without active exploitation proof.

## Expected Findings (Ordered by Likelihood)

1. Outdated/EOL server software (Apache 2.2.x, old IIS) → Medium severity, always reportable
2. ASP.NET debug endpoints (trace.axd, elmah.axd) → Medium, reportable
3. Infrastructure disclosure (CSP, import-map.json) → Low, reportable if combined with other findings
4. CDN misconfiguration (Azure BlobNotFound, S3 404) → Low, context-dependent
5. CORS wildcard on API endpoints → Medium-High, must verify it's not static content
6. Subdomain takeover (dangling DNS) → High if confirmed exploitable