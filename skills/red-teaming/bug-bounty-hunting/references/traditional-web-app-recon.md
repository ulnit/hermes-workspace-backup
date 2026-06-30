# Traditional (Non-SPA) Web Application Reconnaissance

Techniques for identifying and hunting traditional server-rendered web applications — CMS-based sites (WordPress, Drupal), framework apps (Rails, Django, Laravel), and custom server-side apps. These have a fundamentally different attack surface than SPAs.

## Identifying Traditional vs SPA

| Signal | Traditional | SPA |
|--------|-------------|-----|
| HTML body | Full rendered content with `<form>`, `<input>`, server-side comments | Empty `<div id="root">` or minimal shell |
| Meta tags | `<meta name="csrf-param">`, `<meta name="generator" content="WordPress">` | `<meta name="viewport">` only |
| JS bundles | Optional jQuery, inline scripts | Large `bundle.js`, `main.chunk.js`, `runtime.js` |
| Headers | `x-powered-by: WP Engine`, `x-generator: Drupal` | `x-powered-by: Next.js`, `x-nextjs-cache` |
| Navigation | Full page reloads, `<a href>` links | Client-side routing, `pushState` |
| robots.txt | Real paths like `/wp-admin/`, `/cgi-bin/` | Often `Disallow: /` or SPA-generated |
| Error pages | Server-rendered 404 with site theme | SPA shell with client-side error handling |

## WordPress Recon (WP Engine Hosting)

WP Engine aggressively blocks WP-specific paths but the frontend and REST API often remain accessible.

### Paths to test

```bash
# WP-specific (often blocked by WP Engine → 403)
/xmlrpc.php
/wp-login.php
/wp-admin/
/wp-json/wp/v2/users          # User enumeration (often blocked)
/wp-config.php.bak
/.env

# Often accessible even with WP Engine hardening
/robots.txt                    # Reveals allowed/blocked paths
/sitemap.xml                   # Internal URL structure
/wp-json/wp/v2/posts           # Full blog posts + metadata (often accessible!)
/wp-json/oembed/1.0/embed      # Oembed (reveals authors)
/blog/author/<slug>/           # Author enumeration via slug (works when ID blocked)
/wp-admin/admin-ajax.php       # AJAX handler (often explicitly allowed in robots.txt)
```

### Key indicators in robots.txt
```bash
curl -sk https://target.com/robots.txt
# Look for:
#   Allow: /wp-admin/admin-ajax.php    → AJAX endpoint accessible
#   Disallow: /wp-content/uploads/wpforms/ → WPForms installed
#   Crawl-delay: 600                   → Heavily cached
```

### Plugin/version fingerprinting from HTML
```bash
curl -sk https://target.com/ | grep -oP '(ver=[0-9.]+|wp-content/plugins/[^/"]+|wp-content/themes/[^/"]+)' | sort -u
```
Common finds: Yoast SEO version, Contact Form 7, WP Rocket, Marketo Forms.

### Staging site discovery
WP Engine staging uses subdomain pattern: `<project>wpstg.wpengine.com`. Check HTML for `guid` in WP REST API responses which often contain the staging URL. Staging sites on WP Engine use HTTP Basic Auth (`WWW-Authenticate: Basic realm="projectname"`) via nginx.

## Rails App Recon (Heroku)

Rails apps on Heroku have distinct fingerprints.

### Key endpoints to test
```bash
# Authentication pages (server-rendered)
/users/sign_in
/users/sign_up
/users/password/new

# Rails-specific (usually 404 in production)
/rails/info
/rails/info/routes
/sidekiq

# API endpoints (look for operation_name pattern)
/api/v1/catalog?operation_name=initiatePasswordReset
/api/v1/catalog?operation_name=loginUser

# Security disclosure
/.well-known/security.txt       # Often on app subdomain, not www
```

### Rails CSRF tokens
Present in `<meta name="csrf-param" content="authenticity_token">` and `<meta name="csrf-token" content="...">`. The login form typically uses `data-remote="true"` (Rails UJS AJAX) with `action="/api/v1/catalog?operation_name=loginUser"`.

### Heroku headers (information disclosure)
```
heroku-dyno-id: a8348bbe-db55-42a5-a6a8-bb667a1186d7
heroku-dyno-name: web.3
heroku-router-availability-zone: us-east-1b
nel: {"report_to":"heroku-nel",...}
```
These reveal dyno counts (3 in this case), availability zones, and router instances. Low severity but useful for infrastructure mapping.

### Webpack chunk analysis
Rails apps with Webpacker expose chunk manifests in the runtime:
```bash
curl -sk https://app.target.com/assets/packs/js/runtime-*.js | grep -oP '"(\d+):"([^"]+)"' 
```
This reveals module names like `actioncable`, `profiler`, `recorder` — confirming WebSocket usage, monitoring, and session recording features.

## Bugcrowd Program Verification

Before investing time in a target, verify it has an active Bugcrowd program:

```bash
# Method 1: security.txt (fastest, most reliable)
curl -sk https://app.target.com/.well-known/security.txt
# Look for: Contact: https://bugcrowd.com/<slug>

# Method 2: Direct URL check
curl -sk -o /dev/null -w "%{http_code}" "https://bugcrowd.com/<slug>"
# 200 = program exists; 404 = no program

# Method 3: HackerOne check
curl -sk -o /dev/null -w "%{http_code}" "https://hackerone.com/<slug>"
```

**Important**: security.txt is often on the `app` subdomain (not `www`) for SaaS companies. Check both. If neither has it, check `https://<company>.com/security/` or `https://<company>.com/.well-known/security.txt`. 

**Real-world example**: YNAB's security.txt is at `app.ynab.com/.well-known/security.txt` (Bugcrowd program; `www.ynab.com/.well-known/security.txt` returns 404). The app subdomain is where the actual application lives and where security policies are hosted.

## WordPress REST API User/Content Enumeration

When `/wp-json/wp/v2/users` returns 403 (WP Engine default), fall back to:

1. **Author slug enumeration**: `/blog/author/<slug>/` → 200 if user exists, 404 if not. The `Link` header often reveals the user's numeric ID: `rel="alternate"; title="JSON"; type="application/json"` pointing to `/wp-json/wp/v2/users/<id>`
2. **Post metadata**: `/wp-json/wp/v2/posts?per_page=1` is OFTEN accessible even when `/users` returns 403 — returns full posts with author IDs, GUIDs (often revealing staging URLs like `moovitwpstg.wpengine.com`), categories, tags, and featured media
3. **Oembed endpoint**: `/wp-json/oembed/1.0/embed?url=<post_url>` reveals author names publicly
4. **User ID via `/?author=1`**: WP Engine blocks this (403) but author slug enumeration works as a bypass

**WP Engine hardening pattern**: WP Engine blocks `/wp-json/wp/v2/users` and `/?author=N` but often leaves `/wp-json/wp/v2/posts` and `/wp-json/oembed/` accessible. Always test posts endpoint before giving up on content enumeration.

## Cloudflare WAF on Traditional Apps

Traditional web apps behind aggressive Cloudflare WAF (`cf-mitigated: challenge`) are effectively inaccessible from curl/Python. The JS challenge blocks all programmatic access. Unlike SPAs (where cached static assets may bypass CF), traditional apps serve dynamic content that CF challenges every time.

**When all paths return 403 with `cf-mitigated: challenge`**: abandon the target or find origin IPs via DNS history services (SecurityTrails, DNSDB — paid services). Free alternatives (crt.sh, AlienVault) rarely reveal origin IPs for CF-protected sites.

### Cloudflare bypass techniques tried (all failed on webdotcom):
- HTTP/1.0 protocol downgrade
- Googlebot/bingbot User-Agent
- Alternative ports (8080, 8443, 2083, 2096)
- DNS-based origin discovery (MX/SPF records)
- Direct IP access to non-CF subdomains (mail, webmail servers firewalled from HTTP)

**Bottom line**: CF-challenged traditional apps are dead ends without paid DNS history tools.

## Java/JSP Traditional Web Applications

Java web apps (Tomcat, WebLogic, JBoss) have distinct fingerprints and a specific set of vulnerabilities to test.

### Identification

```bash
curl -skI https://webwhois.target.com/login.jsp | grep -iE "(set-cookie|server|x-powered)"
# → Set-Cookie: JSESSIONID=<hex>; Path=/app; HttpOnly; SameSite=Lax
# → Server: Apache  (Apache fronting Tomcat)
```

**Key Java/JSP signals:**
- `JSESSIONID` cookie — Java servlet session (Tomcat, Jetty, WebLogic, JBoss)
- `.jsp` or `.do` URL extensions
- JSTL tags in HTML source: `<c:choose>`, `<c:when>`, `<c:if>`, `<fmt:message>`
- Bootstrap + jQuery (classic Java web app stack)
- `Server: Apache` with JSP pages (Apache mod_proxy → Tomcat)
- Struts/Spring MVC: `.action` extension, `/do/` paths, `.sn` custom extension (SnapNames)

### JSESSIONID Hostname Leak

The `JSESSIONID` cookie often contains the internal hostname, revealing infrastructure:

```bash
curl -skI https://target.com/app/index.jsp | grep "Set-Cookie"
# → Set-Cookie: JSESSIONID=ABC123.appserver2.prod-dc.va3.internal.com; ...
```

The format `appserver2.prod-dc.va3.internal.com` reveals:
- Application server name (`appserver2`)
- Environment (`prod-dc` = production data center)
- Physical location (`va3` = Virginia data center 3)
- Internal domain (`.internal.com` or `.vrsn.com`)

**Real-world example**: Verisign WHOIS (`webwhois.verisign.com`):
```
Set-Cookie: JSESSIONID=FECF5F925....webwhoisapp2.prod-wwhois.va3.vrsn.com
→ webwhoisapp2 = application server 2
→ prod-wwhois = production web WHOIS service  
→ va3 = Virginia data center
→ vrsn.com = Verisign internal domain (not verisign.com)
```

**Report as**: Information Disclosure — Internal hostname leaked via JSESSIONID cookie (`Server Security Misconfiguration → Fingerprinting/Banner Disclosure`, P5).

### Java Attack Surface

```bash
# Session/context paths (Tomcat)
/manager/html                  # Tomcat Manager (CRITICAL if accessible)
/host-manager/html             # Tomcat Host Manager
/examples/                     # Tomcat examples (often left deployed)

# JSP debug/error pages
/error.jsp                     # Custom error page
/debug.jsp                     # Debug endpoints (sometimes left in prod)

# Struts/Spring MVC patterns
/login.do                      # Struts login action
/user/register.action          # Spring MVC action
/search.sn                     # Custom framework extension

# JSTL/facelets (JSF)
/index.xhtml                   # JSF Facelets
/index.jsf                     # JSF pages

# REST endpoints (JAX-RS / Spring REST)
/rest/api/
/api/v1/
```

### Testing methodology

1. **Check JSESSIONID SameSite**: `SameSite=Lax` or `Strict` prevents basic CSRF; `SameSite=None` with `Secure` allows cross-site cookie attachment.
2. **Test for reflected XSS** in search/query parameters — Java apps commonly reflect `<c:out>` output without escaping.
3. **Check for Struts vulnerabilities**: `.action` endpoints with user-controllable parameters may have known CVEs (S2-045, S2-046, S2-057).
4. **Internal path leaks**: JSP error pages often reveal full file paths (e.g., `/opt/tomcat/webapps/app/WEB-INF/jsp/error.jsp`).

### DNS MX/SPF-Based Origin IP Discovery

When Cloudflare protects web traffic but mail servers bypass CF, DNS lookups can reveal non-Cloudflare IPs:

```python
import socket
for domain in ['hostgator.com', 'bluehost.com']:
    for sub in ['mail', 'webmail', 'mx', 'smtp', 'autodiscover']:
        try:
            host = f'{sub}.{domain}'
            info = socket.getaddrinfo(host, 443)
            for i in info[:1]:
                ip = i[4][0]
                # Check if IP is Cloudflare or origin
                print(f'{host}: {ip}')
        except: pass
```

Mail/webmail subdomains often have different IPs than Cloudflare's anycast ranges. Test HTTP on these IPs with `Host` header matching the www domain — sometimes they share origin infrastructure. However, mail servers are typically firewalled from HTTP; this works best for finding adjacent IPs in the same subnet.

## CSRF Testing on API-First Apps

When testing CSRF on modern API-first apps (Rails API mode, token-auth SPAs), the standard CSRF checklist needs adaptation:

### Decision tree

```
Is CSRF token required by the endpoint?
  ├─ YES → CSRF is enforced (no vulnerability)
  └─ NO  → Does the endpoint set cookies?
              ├─ YES → CSRF vulnerability EXISTS (browser auto-attaches cookies)
              └─ NO  → CSRF is IRRELEVANT 
                        → Check response headers: any Set-Cookie?
                        → If auth is token-based (JWT in body, not httpOnly cookie),
                          the browser won't attach credentials to cross-origin requests
```

### Testing methodology

```python
import urllib.request, urllib.parse

# 1. POST without CSRF token, with cross-origin Origin
data = urllib.parse.urlencode({"param": "value"}).encode()
req = urllib.request.Request(url, data=data, headers={
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://evil.com",
    "Referer": "https://evil.com/csrf-attack"
}, method="POST")

# 2. Check response for:
#    - CSRF rejection ('invalid_authenticity_token' in body)
#    - Set-Cookie headers (if none, CSRF is moot)
#    - Business-logic error vs CSRF rejection
#      → "user_not_found" = CSRF disabled but auth fails (expected)
#      → "Can't verify CSRF token" = CSRF enforced

# 3. Only reportable if:
#    a) No CSRF token required
#    b) Endpoint sets cookies (SameSite=None or Lax)
#    c) Endpoint performs state-changing action
```

**YNAB case study**: All catalog endpoints (`loginUser`, `initiatePasswordReset`) accept requests without CSRF tokens and process them (returning business-logic errors, not CSRF rejections). However, no `Set-Cookie` headers are returned — the app uses token-based auth. Conclusion: CSRF is technically absent but has no exploitable impact. Do NOT submit this as a finding.

## Webflow Site Reconnaissance

Webflow is a traditional CMS hosting platform. Sites have distinct fingerprints:

### Identification
```bash
curl -skI https://www.target.com/ | grep -i server
# → server: cloudflare (Webflow uses CF in front)

curl -sk https://www.target.com/ | grep -oP 'data-wf-(site|page)="[^"]+"'
# → data-wf-site="640f6..." data-wf-page="640f6..."
```

### Key indicators
- CSS/JS from `cdn.prod.website-files.com/<site_id>/css/staging-www.*.css`
  - **The `staging-www` prefix in filenames is a Webflow naming convention, NOT a staging leak.** Despite the name, these files are served from `cdn.prod.website-files.com` (production CDN). The `staging-` prefix reflects Webflow's internal site naming (their staging environment before publishing) — the published site references these as production assets. Do NOT report this as a staging environment leak.
- `data-wf-intellimize-customer-id` = Intellimize A/B testing
- `window.__WEBFLOW_CURRENCY_SETTINGS` = e-commerce configuration
- All pages share the same site ID, different page IDs
- `<meta http-equiv=\"refresh\" content=\"360\">` on CF challenge pages — auto-refresh every 6 minutes

### Recon checklist
```bash
# 1. Sitemap — reveals all public pages
curl -sk https://www.target.com/sitemap.xml | grep -oP '<loc>[^<]+</loc>'

# 2. Check for Webflow native forms (POST to Webflow's backend)
curl -sk https://www.target.com/sign-up | grep -oP '(action|data-name)="[^"]+"'

# 3. Check for cross-submission to app subdomain
curl -sk https://www.target.com/sign-up | grep 'action="https://app'
# → If form submits to app.target.com, the marketing→app bridge may have CSRF gaps

# 4. Look for hidden admin/dashboard links
curl -sk https://www.target.com/ | grep -oP '(href|action)="[^"]*"'
```

### Webflow form analysis
Webflow forms can either:
- Submit to Webflow's native backend (safe, no app integration)
- Submit to the app subdomain directly (potential CSRF bridge)

Check the form's `action` attribute. Cross-submission to `app.target.com` means the form bypasses Webflow entirely — testing CSRF on this path is valid.

## Adobe Experience Manager (AEM) Reconnaissance

AEM is an enterprise Java CMS by Adobe. Sites running AEM have distinct fingerprints and a large surface area of administrative endpoints.

### Identification

```bash
curl -sk https://www.target.com/ | grep -iE "(adobe|helix-rum|aem|cq_|granite)"
# → <script src=\"/.rum/@adobe/helix-rum-js@%5E2/dist/micro.js\"></script>
# → platform: 'aem'
# → <meta name=\"template\" content=\"<brand>---base-page\"/>
```

**Key AEM signals:**
- Template naming convention: `<brand>---<template-name>` (e.g., `onetrust---base-page`)
- Adobe Helix RUM JavaScript loaded from `/.rum/@adobe/helix-rum-js@%5E2/dist/micro.js`
- Long base64 content-page-ref hashes in meta tags
- Multi-language paths (`/de/`, `/en/`, `/fr/`) managed by AEM's i18n
- `robots.txt` disallowing AEM-specific paths: `/terms/`, `/support/`, `/signature/`, `/pdf/`

### AEM Attack Surface

AEM exposes many administrative and content-serving endpoints. Test systematically:

```bash
# CRX/JCR repository (most critical — full content repository access)
/crx/de                    # CRX Development Environment (JCR browser)
/crx/packmgr               # Package Manager
/crx/explorer              # Repository Explorer
/crx/repository            # Raw repository access

# Admin consoles
/siteadmin                  # Site Admin (classic UI)
/damadmin                   # DAM Admin
/miscadmin                  # Misc Admin
/useradmin                  # User Admin
/welcome                    # Welcome / landing page
/libs/granite/core/content/login.html   # Granite login
/libs/cq/core/content/login.html        # CQ login

# Apache Sling / OSGi
/system/console             # Felix Web Console (OSGi)
/system/sling               # Sling console
/bin/querybuilder.json      # Query Builder (JSON API — can enumerate content)
/bin/querybuilder.feed      # Query Builder RSS feed
/bin/wcm/contentfinder      # Content Finder (legacy)

# Sling default GET servlet — appending extensions to paths
/content.json               # JSON representation of /content
/content/dam.json           # DAM JSON
/.json                      # Root JSON
/.infinity.json             # Full tree JSON (dangerous — infinite depth)

# Dispatcher bypass / default sites
/content/we-retail           # We.Retail (default AEM demo site)
/content/geometrixx          # Geometrixx (old default AEM site)

# WCMMode (editor modes — may reveal authoring UI)
/?wcmmode=disabled
/?wcmmode=edit
/?wcmmode=preview

# Configuration/info endpoints
/etc/reports
/etc/tags
/etc/blueprints
/etc/designs
/etc/clientlibs
```

### Response interpretation

- **`/crx/de` returning 200/301**: CRX endpoint EXISTS. Follow the redirect (`-L` flag). A 301 to a language-prefixed path (e.g., `/de/crx/de/`) that then 404s means the Dispatcher/Apache is catching and rewriting paths — the CRX DE is NOT actually accessible, but AEM is confirmed.
- **403 with 239-byte body** on `.json`/`.infinity.json`: Sling default GET is blocked at Apache/Dispatcher level. Good AEM hardening.
- **Cloudflare `cf-mitigated: challenge`** on `/bin/querybuilder.json`: The endpoint exists but CF WAF is protecting it.
- **500 on admin paths**: The endpoints exist but are behind `/system/console` authentication or blocked by Dispatcher rules.
- **404 (standard HTML)**: Endpoint doesn't exist or Dispatcher is rewriting to error page.

### AEM Hardening Assessment

Well-configured AEM:
- CRX redirects to 404 via Dispatcher rewrite (not exposed)
- `.json`/`.infinity.json` return 403 (Sling servlet disabled)
- Query Builder behind CF WAF
- Admin consoles return 403/500 (authentication required)
- Default sites (We.Retail, Geometrixx) removed or 404

Poorly-configured AEM:
- `/crx/de/` accessible without auth → CRITICAL
- `.json` extensions returning actual JSON content
- `/system/console` accessible
- Default demo content still present

### Approach

AEM's large surface area means quick probing of 30+ endpoints done in one batch. If all critical endpoints are blocked (403/redirect-to-404), move on — AEM is hardened. If any `.json` endpoint returns content or CRX is accessible, escalate to deep-dive.