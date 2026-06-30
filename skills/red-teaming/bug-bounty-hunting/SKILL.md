---
name: bug-bounty-hunting
description: Automated bug bounty reconnaissance and vulnerability scanning — subdomain discovery, catch-all filtering, live probing, security header checks, exposed file detection, XSS/open-redirect testing, and Nuclei deep scanning. Optimized for resource-constrained environments (Raspberry Pi).
version: 1.3.0
platforms: [linux, macos]
---

# Bug Bounty Hunting

Automated reconnaissance and vulnerability scanning pipeline for bug bounty programs (Bugcrowd, Intigriti, YesWeHack). Designed for environments with limited network access — no Go binaries, no GitHub downloads required.

**⚠️ HackerOne API is ABANDONED (May 2026).** The user has explicitly directed: "摈弃需要HackerOne API调用的任务" (abandon H1 API tasks). H1 API tokens are READ-ONLY and geo-blocked from China. All H1 documentation below is retained for reference only — do NOT use H1 API in new scans. Bugcrowd cookie-based auth is the primary platform.

## Browser Automation (For Registration and Authenticated Testing)

Two tiers of browser automation — use the CDP WebSocket approach for programmatic control; fall back to `agent-browser` CLI for quick one-liners.

### Tier 1: Direct CDP WebSocket (Python — Preferred)

The Chrome DevTools Protocol gives full control: navigate, fill forms, intercept network, run arbitrary JS. More reliable than `agent-browser` for complex interactions.

**Prerequisites on the Pi:**

```bash
pip3 install --break-system-packages websockets
```

**Remote browser setup** (when Pi's 1GB RAM is insufficient):

The user's LAN machine (`192.168.1.12`, Rocky Linux 9.3, 7.5GB RAM) runs Chrome headless on `127.0.0.1:9222` via systemd. Pi connects through an autossh tunnel: `localhost:9223 → remote:9222`. Set `AGENT_BROWSER_CDP_URL=http://localhost:9223` in `~/.hermes/.env`.

**CDP script template** (save to `~/bbtools/cdp_<task>.py`):

```python
#!/usr/bin/env python3
import json, urllib.request, asyncio, websockets

async def main():
    # Get page from CDP
    req = urllib.request.Request('http://localhost:9223/json')
    pages = json.loads(urllib.request.urlopen(req).read())
    
    async with websockets.connect(pages[0]['webSocketDebuggerUrl']) as cdp:
        mid = [0]
        async def send(m, p=None):
            mid[0] += 1
            await cdp.send(json.dumps({'id': mid[0], 'method': m, 'params': p or {}}))
        async def recv(timeout=3):
            try: return json.loads(await asyncio.wait_for(cdp.recv(), timeout))
            except: return None
        
        await send('Page.enable'); await recv()
        await send('Runtime.enable'); await recv()
        await send('Network.enable'); await recv()  # for request capture
        
        # Navigate
        await send('Page.navigate', {'url': 'https://target.com/signup'})
        
        # Wait for load
        for i in range(25):
            msg = await recv(timeout=2)
            if msg and msg.get('method') == 'Page.loadEventFired':
                break
        await asyncio.sleep(3)  # extra for JS hydration
        
        # Inspect / interact
        await send('Runtime.evaluate', {
            'expression': "JSON.stringify({url: window.location.href, title: document.title})",
            'returnByValue': True
        })
        r = await recv(timeout=5)
        if r and 'result' in r:
            print(r['result']['result']['value'])

asyncio.run(main())
```

**Key CDP methods for registration:**
- `Page.navigate` → load a page
- `Runtime.evaluate` → run JS (fill forms, click buttons, extract data)
- `Network.enable` + listen for `Network.requestWillBeSent` → capture POST requests (API endpoints, form data)
- For MUI/React forms use the native setter: `Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, 'value')` followed by `el.dispatchEvent(new Event('input', {bubbles: true}))`

**Reality check — what works and what doesn't:**

| Can automate via CDP | Cannot automate |
|---------------------|-----------------|
| GitHub (server-rendered) | Next.js SPAs (React hydration too slow on remote) |
| Rails apps (server-rendered HTML) | reCAPTCHA v3 (requires browser fingerprinting) |
| Simple HTML forms | Cloudflare JS Challenge (browser can solve but slow) |
| JS-based form filling | Okta OIDC login flows |

### Tier 2: agent-browser CLI (Quick one-liners)

```bash
npm install -g agent-browser

# Navigate + snapshot
npx agent-browser navigate "https://target.com/signup" --timeout 15
npx agent-browser snapshot

# Fill forms (refs from snapshot output)
npx agent-browser fill "e36" "user@email.com"
npx agent-browser click "e26"

# JS eval
npx agent-browser eval "document.title"
```

agent-browser works for simple pages. For SPAs, prefer CDP WebSocket directly.

### Pi Performance Note

Headless Chromium on Raspberry Pi (1GB RAM) is too slow for React/Next.js SPAs (15-30s per page load). Use only for simple HTML pages, or route through the remote LAN browser (192.168.1.12 via CDP). The remote browser handles lightweight pages well (GitHub loaded in ~3s) but still struggles with heavy SPA bundles.

- Python 3 (stdlib only — no pip packages required for core tools)
- `curl` for live probing
- `git` or GitHub PAT for API-based file operations

## Setup (3 steps)

```bash
# 1. Register on platforms (manual — CAPTCHA + email verification required)
#    - HackerOne: https://hackerone.com/sign_up
#    - Bugcrowd:  https://bugcrowd.com/sign-up

# 2. Generate HackerOne API token (needed for program search)
#    https://hackerone.com/settings/api_token → Create API Token

# 3. Run the pipeline
./autoscan.sh example.com
```

### Bugcrowd Authentication (Cookie-Based — Working!)

Bugcrowd **Researcher** accounts do NOT provide API keys or tokens, but **cookie-based authentication works** for programmatic access. You need TWO cookies from a browser session:

1. Log in to Bugcrowd via browser (Okta SSO at `https://bugcrowd.com/user/sign_in`)
2. Open DevTools → Application → Cookies → copy BOTH:
   - `_bugcrowd_session` (JWT — long base64 string)
   - `_crowdcontrol_session_key` (Rails session — base64 with `--` suffix)
3. Use them together in every request:
   ```bash
   curl -s -H "Cookie: _bugcrowd_session=<JWT>; _crowdcontrol_session_key=<KEY>" \
     "https://bugcrowd.com/engagements.json"
   ```

**Session decoding**: The `_bugcrowd_session` JWT contains readable JSON in the payload (base64-decode the middle segment between the dots). You can verify the username by checking the Bugcrowd programs page which embeds user data as React props.

**Cookie expiration**: Sessions expire in hours, not days. Re-authentication requires the full Okta OIDC flow — the user must provide their password and any 2FA Google Authenticator code when prompted. See `references/bugcrowd-cookie-setup.md` for the fastest path (user pastes cookies from DevTools), or `references/bugcrowd-okta-login.md` for the automated Okta OIDC + MFA login flow.

**Known 401 pitfalls**:
- Using only one cookie (`_crowdcontrol_session_key` without `_bugcrowd_session`) → OIDC redirect
- Using cookies on `tracker.bugcrowd.com` endpoints — some paths require the tracker domain
- Password special characters (`$`, `#`) getting mangled by bash — write the payload to a file and use `-d @file` or Python's `json.dumps()` to handle escaping

### Bugcrowd API Endpoints (Researcher Access)

The key API is at `bugcrowd.com`, not `tracker.bugcrowd.com`:

| Endpoint | Purpose |
|----------|---------|
| `GET /engagements.json?limit=200` | List all available bounty programs (218+ programs) |
| `GET /engagements.json?search=<term>` | Search programs by name |
| `GET /engagements/<slug>/target_groups.json` | Program scope (may require auth, varies by program) |
| `GET /programs` | HTML page with embedded React user data (verify login) |
| `POST /engagements/<slug>/submissions` | Create submission draft (requires form CSRF, not meta CSRF) |
| `GET /submissions.json?draft=true` | List draft submissions |
| `GET /vrt.json` | Full Bugcrowd VRT taxonomy tree (requires auth cookies). Use this to search for exact category/variant IDs before submitting. Search with `python3` to find matching paths for your finding type. |

### Bugcrowd Report Submission — PREFER MANUAL FORM-FILL

**API submission is unreliable and should NOT be the primary approach.** The API has too many failure modes (CSRF expiry, VRT field validation, session timeout, empty drafts). **The form-fill approach consistently works** (3/3 successes: BitGo, web.com Apache, web.com ASP.NET).

#### Manual Form-Fill Submission (PRIMARY METHOD — Proven 3/3)

1. Write the report content to `~/bbtools/reports/<target>-<finding>.md`
2. Give the user a complete table of fields to fill in the Bugcrowd web form. **Use the field-sheet format** — one field per line with backslash separators, no markdown tables needed:

```
Submission title: <specific descriptive title>
Target: <hostname from availableTargets list>
VRT Category: <Category → Subcategory → Variant> (VRT ID: <id>)
URL / Location of vulnerability: https://host/path
Description: <full report in English with Summary, Steps to Reproduce (curl commands), Impact, Remediation>
```

3. The user fills the form manually in their browser (which has a valid session) — no CSRF issues, no VRT validation quirks, no empty drafts.

**Why this works when API fails:**
- Session is always fresh (user just logged into browser)
- CSRF token is handled by the browser automatically
- VRT selection is done via the UI dropdown, bypassing API validation
- The user can see the draft and verify content before submitting
- No debugging of HTTP errors required

#### API Submission (Fallback — Unreliable)

When API submission is attempted, the CSRF token from the form differs from the page meta tag. Extract from `data-react-props`:

```python
import re, html, json
content = response.text
for m in re.finditer(r'data-react-props=\\"({.*?createUrl.*?})\\"', content):
    props = html.unescape(m.group(1))
    data = json.loads(props)
    form_csrf = data['csrfToken']
```

**API pitfalls (3/3 manual succeeded where API repeatedly failed):**
- Meta CSRF ≠ form CSRF → 404
- `vrt_id` validates against program's available VRT categories; disabled subcategories (e.g., `unsafe_cross_origin_resource_sharing` had `priority: null` on BitGo) reject the submission silently → empty draft
- Session cookies expire in hours → 302 redirects on all endpoints
- Without `vrt_id`, submission saved but empty in UI
- Publish endpoint (`/submissions/<uuid>/publish`) returns 404 even with correct CSRF
- **Bottom line:** don't waste time debugging API submission. Use manual form-fill.

**API pagination (verified June 2026)**: `/engagements.json` pagination WORKS — `?limit=24&offset=N` returns distinct pages. With 221 total programs, offset 0-216 covers all entries. However, program entries may duplicate across pages due to server-side ranking changes between requests. Always deduplicate by program name when aggregating multiple pages. The API returns all key fields: `name`, `briefUrl`, `scopeRank`, `rewardSummary`, `industryName`, `accessStatus`.

**High-value targets identified (June 2026)**: Okta ($100-$75K), Zendesk ($100-$50K), AXIS OS ($500-$40K), Immutable ($50-$25K), Chime ($50-$20K), eToro ($100-$15K), Bitpanda ($100-$15K), Fireblocks ($20-$12K), Blockchain.com ($100-$10K), Verisign ($100-$10K). Most are behind Cloudflare or heavy WAF — automated scanning returns 0 findings on all targets regardless of scopeRank.

**Brief/Targets endpoints**: `/engagements/<slug>/brief` and `/engagements/<slug>/targets` return empty responses — the brief/target data is loaded via SPA JavaScript, not as a separate API endpoint. Use the browser to view program scopes.

**Program data from `/engagements.json`** includes: name, tagline, reward range, industry, brief URL, access status, service level. Use `bc.py` (scripts/bc.py) as a wrapper — it mirrors the `h1.py` API for HackerOne.

See `references/bugcrowd-program-urls.md` for the full 24-program list with target domains, accessibility status, and IDOR potential ratings.

**⚠️ PROGRAM NAME ≠ SCOPE.** The engagement name in the program list does NOT guarantee that all `<brand>.com` subdomains are in scope. Always verify actual targets before writing reports. The submission edit page's `data-react-props` contains `availableTargets` — this is the ground truth. Example: "Web.com Bug Bounty" only covers bluehost.com, networksolutions.com, hostgator.com — NOT web.com itself. Reports on portal.web.com and webmail.web.com are out of scope and will be rejected.

**Staging/Internal domains in scope:** Some Bugcrowd programs expose staging or internal development domains as targets instead of the production `app.*.com` domain. Always check the actual target list — you may find richer findings on staging. Example: YNAB's program lists `staging-api.bany.dev` and `staging-app.bany.dev` (internal `bany.dev` dev domain) but NOT `app.ynab.com`. The staging environment had the same bugs plus additional internal infrastructure disclosure (dev S3 buckets, internal analytics/experiments endpoints). See `references/ynab-scope-targets.md` for the full YNAB target list and findings.

**Scope discovery (reliable method):**
1. Create a draft submission at `https://bugcrowd.com/engagements/<slug>/submissions/new`
2. Fetch the edit page and extract `data-react-props` → look for `availableTargets` and `vrtOptions`
3. Match your finding to an available target. If none matches, your finding is out of scope for this program.
4. The `updateUrl` in `data-react-props` is the PATCH endpoint: `PATCH /engagements/<slug>/submissions/<referenceNumber>` with form CSRF token.

**Target selection from Bugcrowd**: prefer programs with smaller reward ranges ($125-$3,000) in non-tech industries (retail, hospitality, government) — they get less attention from researchers. Examples: Under Armour ($125-$2,500 retail), HostGator LATAM (Points-$2,500 hosting), Just Eat Takeaway ($100-$4,500 hospitality).

**Under Armour pattern**: retail companies on Salesforce Commerce Cloud (Demandware) expose Business Manager admin login at `/on/demandware.store/Sites-Site/default/ViewApplication-DisplayWelcome`. This is standard SFCC configuration. The Site Import/Export status endpoint (`ViewSiteImpex-Status`) may return HTTP 200 but the body is an `AMLogin` template — authentication is still required. Check the response body, not just the HTTP code.

### Okta OIDC Login Flow (for session renewal)

If 2FA is enabled, the Okta `/api/v1/authn` flow returns `status: MFA_REQUIRED` after successful password auth, listing available factors (usually `token:software:totp` for Google Authenticator).

## Strategy for Earning Bounties (Money-First Approach)

**The goal is to get paid, not to find every possible bug.** This shapes every decision. However, bug bounty is ONE income stream — the user's primary goal is automated income across multiple channels. When bug bounty stalls (no auth, CF blocks, P5-only findings), pivot to the `automated-income` skill for alternative streams. Do NOT tunnel-vision on bug bounty alone.

### Real-World Calibration (May 2026 — 8 reports, $0 bounty)

**Every finding type we've tried has failed to earn money.** Use this as a filter BEFORE investing time:

| Finding Type | Reports | Outcome | Verdict |
|-------------|---------|---------|---------|
| config.js token (Rollbar/Sentry) | 1 (H1) | Duplicate — "public by design" | **❌ NEVER submit** |
| CORS misconfiguration | 2 (BC) | not_applicable + not_reproducible | **❌ Waste of time** |
| Stack trace exposure | 1 (BC) | not_applicable | **❌ Not a finding** |
| Subdomain takeover (S3+CF) | 1 (BC) | not_reproducible | **❌ Too hard to prove** |
| EOL server (Apache 2.2.3) | 1 (BC) | informational, no bounty | **⚠️ P5 only** |
| Info-disclosure (Datadog RUM, SAML, JSESSIONID) | 2 (BC) + 1 pending | informational + pending | **⚠️ P5 only, no money** |

**Pattern**: P4-P5 information disclosure, CORS, stack traces, and EOL server reports do NOT earn bounties on Bugcrowd. Programs consistently reject them or mark them informational. The only path to money is higher-impact findings (XSS, SSRF, IDOR, auth bypass, SQLi).

**⚠️ Do NOT submit any of these finding types unless you have confirmed exploitation impact beyond "information disclosure."**

1. **Depth > Breadth.** Batch-scanning 80+ programs yields diminishing returns after the first few config.js/CORS hits. After 50 H1 programs (26 accessible), the scan yielded 0 findings — the Interseller pattern is rare. Instead: pick ONE low-competition program and exhaust it — subdomain enumeration, per-subdomain manual recon, every endpoint tested. web.com alone yielded 3 reportable findings from one session.

**⚠️ Self-check:** If you find yourself scanning 3+ programs in a single session with 0 findings, you are violating this rule. Stop immediately. Pick the most promising single target from what you've seen and deep-dive it — brute-force subdomains, probe every endpoint on every subdomain, check for legacy infrastructure. One deep web.com session produced 3 reports; 14 shallow scans of OneTrust/Magic Labs/Fireblocks/Moovit/etc. produced 0. The ratio is unambiguous.

2. **Lowest competition first.** Bugcrowd `scopeRank` (1–4) is the best predictor of success. Rank 1 programs (Web.com, HostGator, SnapNames, Magic Labs, OneTrust, YNAB) get the least researcher attention. Sort all programs by scopeRank and work top-to-bottom. Lower rewards = less competition = higher chance of being first to find a bug.

3. **Non-tech industries are gold.** Retail (Under Armour), hospitality (Just Eat Takeaway), government (City of Vienna), and web hosting (Web.com, HostGator) have lower security maturity than tech companies. Their subdomains reveal legacy infrastructure (Apache 2.2.3, ASP.NET WebForms, SquirrelMail) that tech companies patched years ago.

4. **Lagacy infrastructure is the new config.js.** The config.js token leak pattern (Interseller) worked once but is rare now. The more reliable pattern: find old servers running EOL software. Web hosting companies in particular leave decommissioned services running on ancient stacks (Apache 2.2.3 from 2006 on webmail.web.com, ASP.NET trace.axd on portal.web.com).

5. **Manual form-fill submission over API.** Bugcrowd API submission has too many failure modes (CSRF expiry, VRT validation, session timeout). The form-fill approach (give user a table of fields to copy into the web form) works every time (3/3). Don't debug API submission — skip straight to manual.

6. **Write reports immediately.** When you find a finding, write and submit the report before moving to the next target. This prevents context loss and ensures the submission window stays open (sessions expire). Reports written to `~/bbtools/reports/<target>-<finding>.md`.

### Account Registration & IDOR Testing (May 2026)

The path to authenticating testing is IDOR, auth bypass, privilege escalation. Registering accounts is the prerequisite. Here's what works and what doesn't.

**Confirmed registration surface (May 23, 2026):**

| Program | Can Register? | Blocker | Workaround |
|---------|--------------|---------|------------|
| **YNAB staging** | ✅ with manual browser | Castle anti-fraud (IP-level) | User registers from their browser → shares credentials |
| Code.org | ⚠️ theoretically | CSRF 422 on POST | Use CDP browser for JS-driven account_type step first |
| WebMD | ⚠️ has form | reCAPTCHA | User solves CAPTCHA in browser |
| MyFitnessPal | ❌ | Next.js SPA + reCAPTCHA v3 | — |
| Bluehost/HostGator | ❌ | Cloudflare JS Challenge | — |
| Under Armour | ❌ | No web registration page (404) | — |
| Martindale | ❌ | Registration page 404 | — |

**The manual registration pattern (proven May 23):**
1. Agent finds a program with a simple, non-SPA signup form and no reCAPTCHA
2. User registers in their local browser in ~30 seconds
3. User shares credentials
4. Agent logs in via API, captures session, tests IDOR

This is the only reliable path to authenticated testing when Castle/CF/reCAPTCHA block automation.

**YNAB staging specifics** (see `references/ynab-registration.md`):
- Signup form: `https://staging-app.bany.dev/users/sign_up` — email + password + checkbox
- API: `POST /api/v1/catalog?operation_name=signupUser` (form-encoded)
- Login: `POST /api/v1/catalog?operation_name=loginUser` (form-encoded)
- Castle blocks all signups from Pi's IP — use manual registration
- $100–$3,000 bounty range

See `references/bugcrowd-submission-template.md` for the full template with worked examples (BitGo CORS, web.com Apache, web.com ASP.NET, Bluehost gateway stack trace, SnapNames subdomain takeover).

```
Target domain → subenum.py (subdomains) → filter_domains.py (catch-all removal) → autoscan.sh (live probe + vulnscan) → nuclei (deep scan) → results/
```

### Tool Chain

| Tool | Function | Dependencies |
|------|----------|-------------|
| `scripts/subenum.py` | Subdomain discovery (crt.sh, AlienVault, urlscan) | Python stdlib |
| `scripts/enum_subs.py` | Alternative subdomain enum (OTX, URLScan, brute-force) | Python stdlib |
| `scripts/filter_domains.py` | Catch-all domain removal (concurrent probing) | Python stdlib |
| `scripts/vulnscan.py` | XSS, open redirect, exposed files, security headers | Python stdlib |
| `scripts/autoscan.sh` | One-command pipeline orchestrator | bash + curl |
| `scripts/daily-bb-scan.sh` | Lightweight daily scan cron job (15 targets, info templates only) | bash + curl + nuclei |
| `scripts/smart-vpn.sh` | On-demand VPN — only connects when a target is blocked | bash + openvpn |
| `scripts/h1.py` (symlink; working copy at `~/bbtools/h1.py`) | HackerOne API wrapper (programs, reports, scopes, submit) | Python stdlib |
| `scripts/bc.py` (symlink; working copy at `~/bbtools/bc.py`) | Bugcrowd API wrapper (engagements, targets, scope, submission) | Python stdlib + session cookies |
| `nuclei` (optional) | Deep template-based vulnerability scanning | Pre-built binary (no Go needed) |
| `nuclei_rotator.py` (optional) | Nuclei wrapper with proxy rotation — scans each target through a different proxy from the pool | Python stdlib + nuclei + proxy_pool.py |
| `proxy_pool.py` (optional) | Free proxy rotation from 15 GitHub sources | Python stdlib — see `references/free-proxy-rotation.md` |

### Domain Filtering (Critical Step)

Many subdomains are catch-all servers (return same response for every path). These produce massive false positives. Always filter BEFORE scanning:

```bash
python3 scripts/filter_domains.py live.txt
# Output: real_DOMAIN.txt, catchall_DOMAIN.txt, cf_blocked_DOMAIN.txt
```

Uses 10 concurrent workers with 5s timeouts. Requests a random path (`/nuclei-probe-x7k3m9p2q.html`) — if it returns same status + body length as root, it's catch-all. Expect 40-60% real vs catch-all ratio.

## Nuclei Deep Scanning

### Installation (No VPN Required)

**Option A: Pre-built binary (preferred — works without mirror):**

Download pre-built arm64 binary directly from GitHub releases — no Go toolchain, no mirror needed:

```bash
# v3.8.0 confirmed working on arm64 Pi (Debian trixie)
VER="3.8.0"
curl -sL "https://github.com/projectdiscovery/nuclei/releases/download/v${VER}/nuclei_${VER}_linux_arm64.zip" -o nuclei.zip
unzip -o nuclei.zip && chmod +x nuclei && mkdir -p ~/go/bin && mv nuclei ~/go/bin/nuclei
export PATH=$HOME/go/bin:$PATH
nuclei -version
```

Templates (clone directly from GitHub — 13,103 YAML templates):
```bash
git clone --depth 1 https://github.com/projectdiscovery/nuclei-templates.git ~/bbtools/nuclei-templates
# Or update existing:
cd ~/bbtools/nuclei-templates && git pull --depth 1
```

**Note:** `nuclei -ut` updates templates to `~/.config/nuclei/` by default. Point to your templates dir with `-t` flag at scan time. For Pi, use the focused template subset (~977 templates) instead of the full 13K set — see `references/nuclei-focused-templates.md`.

Templates (also via mirror):
```bash
curl -L -o templates.zip \
  "https://ghproxy.net/https://github.com/projectdiscovery/nuclei-templates/archive/refs/heads/main.zip"
unzip templates.zip && mv nuclei-templates-main nuclei-templates
```

**Option B: Compile from source (arm64 Pi, no sudo):**

When pre-built binaries are unavailable or outdated, install Go to home directory and compile:

```bash
# Install Go to ~/go (no sudo required)
GO_VER="1.23.4"
curl -sL "https://go.dev/dl/go${GO_VER}.linux-arm64.tar.gz" | tar -C $HOME -xz
export GOROOT=$HOME/go GOPATH=$HOME/go PATH=$GOROOT/bin:$GOPATH/bin:$PATH
# Persist in ~/.bashrc
echo 'export GOROOT=$HOME/go' >> ~/.bashrc
echo 'export GOPATH=$HOME/go' >> ~/.bashrc
echo 'export PATH=$HOME/go/bin:$PATH' >> ~/.bashrc

# Install nuclei
go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
```

**Pitfall:** `sudo` requires a TTY on this Pi — do NOT use `sudo tar -C /usr/local`. Always install Go to `$HOME/go`. Also, `GOPATH` must be set explicitly (`go env` defaults to `~/go` but `go install` needs it in the environment). Compilation on arm64 takes 5-10 minutes for nuclei with all dependencies.

### Raspberry Pi Optimization

Nuclei on Pi is resource-constrained. Full 13K+ template set takes 45+ seconds per target just to load. **Critical optimizations:**

- **Tiered template strategy (MANDATORY on Pi — confirmed timings May 2026).** Start with the ultra set (142 templates, ~8s/target), escalate to focused (977 templates, ~45s/target) only if ultra finds nothing. Full 13K is only for non-Pi hardware (takes 45+s just to parse on Pi). See `references/nuclei-focused-templates.md` for creation scripts and counts. **Shell output is buffered in background processes** — check output files directly (e.g., `cat scan_results/nuclei_ultra_*.txt`), not stdout logs. Running multiple nuclei instances simultaneously crashes the Pi — always `pkill -9 -f nuclei` before retrying.
- **Direct scanning is preferred over proxy rotation.** Most Bugcrowd targets are accessible from residential IPs. Proxy rotation adds latency and dead proxies cause timeouts (a single dead proxy can hang the entire scan). Use direct scanning first; only add `-proxy` if you hit rate limits or IP bans. Sequential shell loop (`for target in $(cat targets.txt); do nuclei -u $target ...; done`) is faster and more reliable than multi-threaded proxy rotator scripts on Pi.
- **Bugcrowd `/engagements.json` pagination WORKS (re-verified June 2026).** `?limit=24&offset=N` returns distinct pages — 221 total programs across all pages. Some entries may duplicate across pages due to server-side ranking changes; deduplicate by program name. The `nuclei_rotator.py` script exists for proxy rotation when needed, but the simple sequential shell loop (`for target in $(cat targets.txt); do nuclei -u $target ...; done`) is faster and more reliable.
- **`-tags`** — Use with root templates dir (`-t nuclei-templates/ -tags exposures,misconfig,...`) for faster filtering than per-directory scanning
- **Single target first** — `-u` not `-l` for initial probe; validate on 1-2 hosts before scaling
- **Rate limit 30** — `-rl 30` is safe; going lower wastes time, higher risks bans

```bash
# Fast targeted scan (single host, tagged templates)
./nuclei -u https://target.com \
  -t nuclei-templates/http/ \
  -tags xss,sqli,ssrf,lfi,rce,ssti,idor,exposure,token,config,debug,disclosure,cors,takeover,panel \
  -severity low,medium,high,critical \
  -duc -silent -rl 30 -timeout 8 -stats
```

### Target Selection Strategy

1. **Use HackerOne API first** — `python3 scripts/h1.py find-targets --limit 20` gives scored, filtered results
2. **Staging environments are gold** — some programs only offer bounties for staging URLs. These are often less defended. Airtable, for example, has bounty-eligible scopes on `*.staging.airtable.com` and `api-staging.airtable.com` — the production site is out of scope
3. **Start with mid-tier VDP programs** — companies large enough to have scope but not FAANG-level security teams
4. **Look for acquisitions** — companies that acquired smaller services often have less-secure legacy subdomains
5. **Check subdomain diversity** — if a target has 100+ subdomains, chances of a less-maintained one increase
6. **Validate findings manually** — catch-all servers and Cloudflare blocks cause the most false positives

**Staging scanning checklist:**
- Read program policy carefully — some explicitly prohibit staging scanning
- Check if staging assets are `eligible_for_bounty` via the scopes API
- Staging often has: no CAPTCHA on signup, debug endpoints, test credentials, verbose errors
- Next.js/SPA staging sites return 200 on all paths — don't confuse with file exposure
- Always check `robots.txt` on staging (it usually says `Disallow: /`)

### Well-Defended Targets & Hard Blockers

Companies like KAYAK, Google, Facebook often return 0 findings from automated scans. Move on quickly — the time-to-finding ratio is too poor.

**Expected hit rate calibration (real-world data from Raspberry Pi, updated June 2026):**
- **18 Bugcrowd targets** (Kayak/Render/YNAB/Monzo/eToro/Web.com, all scopeRank 1-4) scanned with 142 ultra templates → **0 findings**. This is NORMAL for well-funded companies.
- **7 scopeRank=1 "fresh" targets** (Zendesk $50K, Fireblocks $12K, Blockchain.com $10K, Bitso $7.5K, Moovit $7K, BitGo $4.5K, Magic Labs $3K) scanned with 142 ultra templates → **0 findings**. Even the least-hunted programs yield nothing from automated scanning.
- **Bottom line**: automated nuclei scanning on ANY Bugcrowd target (regardless of scopeRank) has a near-zero hit rate. The template-based approach only finds bugs on brand-new/undefended targets that don't exist on Bugcrowd. After 25+ targets with 0 findings, STOP scanning and pivot to manual recon or product monetization.
- 10+ targets scanned via Nuclei (mid-to-large companies) → 0 template hits on all targets. This is NORMAL for well-funded companies — their WAFs and patch cycles are faster than public template releases.
- Manual client-side recon (config.js, route metadata, CSP headers) → ~1 finding per 5-8 **well-chosen** targets. Batch-scanning 50+ programs blindly yields ~0 findings; pre-filter for SaaS apps (not static marketing sites) and target app/api subdomains. After scanning 50 H1 programs (26 reachable, 0 config leaks found): the Interseller pattern is rare — most SPAs no longer expose config.js tokens.
- Successful findings: Interseller (Greenhouse) Rollbar token in config.js, BitGo CORS wildcard on API — both found via targeted manual recon, NOT batch scanning.

**Strategy shift**: Lead with manual recon first (config.js, route enumeration, CSP headers). Only run Nuclei if manual recon finds interesting endpoints. The automated scanner acts as a second pass, not the primary tool.

**Prime H1 Targets (Accessible, No CF Block):**
**Ubiquiti Inc. (`ui`)** — `*.ui.com` + `*.ubnt.com` wildcards. No CF blocking. Full recon in `references/ubiquiti-recon.md`. S3+CloudFront hosted SPAs with separate backend APIs on `*.svc.ui.com`. community.svc.ui.com runs Apollo GraphQL (field-suggestion enumeration works). Multiple accessible apps: account.ui.com (SSO/auth), store.ui.com (e-commerce), community.ui.com (forum), design.ui.com, portal.ui.com, ispdesign.ui.com (has registration via SPA), drop.ui.com (UniFi Drive file sharing). Internal services: megaphone.svc.ui.com (v0.21.1), cloudaccess.svc.ui.com (AWS API Gateway), unifi-hosting.svc.ui.com (Gunicorn 19.8.1, HAL+JSON API at /api/), elevation.svc.ui.com (public geo data, not a finding), account-cdn.stg.svc.ui.com (staging CDN, locked). Report submitted 2026-05-29: GraphQL field-suggestion schema enumeration.

**Hard blockers — abandon immediately (not worth bypassing):**
| Signal | Meaning | Example |
|--------|---------|---------|
| HTTP 403 + `_pxhd` cookie | PerimeterX bot detection | GoodRx (www.goodrx.com) |
| HTTP 403 + Cloudflare challenge | Cloudflare WAF (non-API) | Many SaaS sites |
| HTTP 403 + `cf-mitigated: challenge` | Cloudflare JS challenge (newer header) | Blockchain.com |
| All API endpoints return HTML | WAF blocking all programmatic access | GoodRx |
| Connection timeout on all hosts | Target unreachable (geoblocked) even with VPN | Fireblocks, Bitso, CoinMate.io |
| All endpoints return 401 + `www-authenticate: Bearer` | OAuth2 Angular SPA — every route needs auth token | OneTrust (pentest-app, uat) |
| Set-Cookie: `_abck` + `bm_sz` (Akamai Bot Manager) | Enterprise bot detection — all paths return "Access Denied" | Optus (my.optus.com.au) |
| All API endpoints require auth + no public signup | Enterprise SaaS — no entry point for testing | Greenhouse, Interseller |
| Staging with proper auth on all routes | Well-configured — no unauthenticated access | Airtable staging |

Do NOT spend time trying to bypass PerimeterX or Cloudflare WAFs — the effort-to-reward ratio is terrible. Move to the next target.

**⚠️ CRITICAL: The user explicitly demands revenue.** The user said \"你现在一毛钱都没给我挣到吧？反思下吧\" — meaning bug bounty infrastructure and automated scanning are worthless without actual bounties. After 25+ targets with 0 findings, the automated scanning approach is a dead end. When bug bounty stalls, **immediately pivot to product monetization** via the `automated-income` skill. Do NOT tunnel-vision on more infrastructure (proxy pools, template sets, Go installations) — these generate $0 return. The correct pattern: scan 5-7 fresh targets → if 0 findings, spend the rest of the session on product sales (PayPal links, Dev.to articles, agent-store updates).

**Cloudflare JS Challenge (cType: 'interactive'/'managed') is a HARD BLOCKER even with VPN.** The VPN changes your IP but curl cannot execute the JavaScript challenge required to proceed. Targets returning `Just a moment...` with `cType: 'interactive'` in the page source are unreachable from curl. Out of 6 CF-blocked Bugcrowd programs tested through VPN, 5 returned JS challenges; only 1 (Internet Brands) had sub-brands without CF. This means: CF-blocked = effectively dead unless you switch to a real browser.

**Corporate-parent-with-sub-brands pattern:** When the parent company's main domain is CF-blocked, check their acquired brands. Example: Internet Brands → Nolo, Martindale, WebMD — all three had different CF configurations and were accessible. Always check the "about us" or "brands" page on the corporate site to find alternative entry points.

## VPN (On-Demand Only)

**⚠️ When a target returns `000` (timeout/unreachable), immediately try VPN before giving up.** The VPN is already configured and often running — check with `bash ~/bbtools/smart-vpn.sh status`. If not running: `bash ~/bbtools/smart-vpn.sh start`. The user expects the agent to automatically try VPN when targets are blocked, not to skip them without attempting.

In network-restricted environments, use the VPN ONLY when a target is unreachable — do not keep it running by default. The preference is: stay off VPN, connect when blocked, disconnect when done.

```bash
# Manual control
bash scripts/smart-vpn.sh start       # Connect
bash scripts/smart-vpn.sh stop        # Disconnect
bash scripts/smart-vpn.sh status      # Check

# Auto-detect: tries direct first, starts VPN only if blocked
bash scripts/smart-vpn.sh test https://github.com
```

OpenVPN config must be an autologin profile (embedded cert + key). Install: `sudo apt-get install -y openvpn`. Do NOT create a systemd auto-start service for the VPN — the user prefers it off by default.

## Step 1: Subdomain Enumeration

```bash
python3 scripts/subenum.py example.com
# Output: subs_example.com.txt
```

Sources (all free, no API keys):
- **crt.sh** — Certificate Transparency logs (most comprehensive)
- **AlienVault OTX** — Passive DNS records
- **urlscan.io** — Historical scan data

### Subdomain Enumeration Fallback: Manual Brute-Force

When crt.sh is blocked (returns empty/error) and urlscan/AlienVault find only 0–3 subdomains, fall back to manual brute-force with common names. This often uncovers 5–10 subdomains that the automated sources missed:

```bash
# Common subdomain names for web hosting/domain companies
for sub in api app my portal admin cpanel webmail mail secure store shop \
           billing support status dev staging test beta; do
  code=$(curl -sk --connect-timeout 3 --max-time 5 -o /dev/null -w "%{http_code}" \
    "https://$sub.target.com/" 2>/dev/null)
  [ "$code" != "000" ] && [ "$code" != "404" ] && echo "$sub.target.com -> $code"
done
```

**Priority order for brute-force names:**
1. `app`, `api`, `my`, `portal` — customer-facing apps and APIs (most likely to have vulnerabilities)
2. `webmail`, `mail`, `cpanel` — legacy infrastructure (often running outdated software)
3. `billing`, `support`, `status` — operational services
4. `dev`, `staging`, `test`, `beta` — development environments (gold for bug bounty)

After discovering subdomains, probe each one individually — don't batch-scan them. Server diversity is high across subdomains of the same company (e.g., web.com had Apache 2.2.3 on webmail, nginx on my, IIS on support, Azure/CDN on app, ASP.NET/IIS on portal).

See `references/traditional-web-app-recon.md` for CMS fingerprinting (WordPress, Rails, AEM), form-based endpoint discovery, security.txt verification, and platform-specific vulnerability patterns.
See `references/graphql-field-suggestion.md` for the complete technique guide.\nSee `references/bugcrowd-vrt-search.md` for programmatic VRT taxonomy search (find exact category/subcategory/variant IDs) and `availableTargets` extraction from the submission edit page.
See `references/bugcrowd-okta-login.md` for the automated Okta OIDC + MFA login flow when session cookies expire.
See `references/submission-outcomes.md` for the complete record of which finding types got accepted/rejected (8 reports, $0 earned as of May 2026). Consult this BEFORE choosing a vulnerability type to pursue.
See `references/infrastructure-healthcheck.md` for network diagnostics, gateway watchdog setup, SSH troubleshooting, and credential expiration tracking.
See `references/client-side-recon.md` for a compact checklist and severity guide.
See `references/cors-misconfiguration.md` for CORS detection patterns, including the BitGo case study and Bugcrowd VRT submission pitfalls.
See `references/false-positive-patterns.md` for a quick-reference guide to distinguishing real findings from false positives in config.js, CORS, open redirect, CSP, and SFCC checks.
See `references/github-secret-scanning.md` for the full pattern catalog, batch-search commands, and false-positive reference.
See `references/bugcrowd-submission-template.md` for the manual form-fill template and worked examples.
See `references/bugcrowd-submission-format.md` for markdown formatting rules — the Bugcrowd editor does NOT handle pipe tables or HTML tags correctly.
See `references/web-hosting-targets.md` for the web hosting company playbook.
See `references/bugcrowd-fresh-targets.md` for the latest unscanned high-value Bugcrowd programs (June 2026).
See `references/info-disclosure-patterns.md` for internal infrastructure disclosure techniques — JSESSIONID hostname leaks, SAML SSO configuration exposure, CSP infrastructure enumeration, Heroku headers, and Datadog RUM key in CSP. These are quick P5 wins when deeper findings aren't available.
See `references/verisign-recon.md` for Verisign program details, WHOIS application architecture, and internal domain mapping.
See `references/ynab-scope-targets.md` for YNAB's full Bugcrowd target list and current account status.
See `references/graphql-field-suggestion.md` for Apollo Server schema enumeration technique.
See `references/codeorg-registration.md` for Code.org's Rails registration controller source, API endpoints, and CSRF troubleshooting.
See `references/bugcrowd-program-urls.md` for the full 24-program list with target domains, curl accessibility, and IDOR potential ratings (May 2026).
See `references/ynab-registration.md` for YNAB staging's exact signup API endpoint, Castle anti-fraud bypass strategies, and IDOR test plan.
See `scripts/cdp_signup.py` for a reusable CDP WebSocket browser automation template (navigate, fill forms, capture POST requests).
```bash
# Single URL
python3 scripts/vulnscan.py https://example.com

# Batch from file
python3 scripts/vulnscan.py -f live.txt
```

Checks performed:
- **Exposed files**: `.git/config`, `.env`, backups, configs, admin panels, phpinfo
- **Security headers**: Missing CSP, HSTS, X-Frame-Options, etc.
- **Reflected XSS**: Tests common parameters with `<script>` payload
- **Open redirects**: Tests redirect params for arbitrary URL injection

## Step 3: Full Pipeline

```bash
bash scripts/autoscan.sh example.com
# Output: scan_example.com_YYYYMMDD_HHMM/ containing:
#   subdomains.txt     — all discovered subdomains
#   live.txt           — live HTTP services with status codes
#   tech.txt           — server headers + page titles
#   nuclei-results.txt — vulnerability findings
```

## Checking Report Status

To check the status of all submitted reports across both platforms, see `references/checking-report-status.md` — covers HackerOne API (`GET /v1/hackers/reports/<id>`) and Bugcrowd cookie-based HTML scraping (`/submissions` data-react-props parsing). For full programmatic login when cookies expire, use `references/bugcrowd-okta-login.md`.

## HackerOne Report Submission

### ⚠️ Pre-Submission Duplicate Check (MANDATORY)

**Before writing ANY HackerOne report, search for existing reports on the same program with the same vulnerability type.** The H1 API allows searching your own reports, which can reveal if the same token/endpoint was already reported.

```bash
# 1. List all your existing reports for the program
TOKEN="eZYPITAcQd3RoJlWpQK00njt+yHeYccQmCT+BasSCfw="
USER="sean_tjw_pi"
curl -s -u "$USER:$TOKEN" \
  "https://api.hackerone.com/v1/hackers/me/reports?filter[program][]=<program_handle>" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); [print(f'{r[\"id\"]} | {r[\"attributes\"][\"state\"]} | {r[\"attributes\"][\"title\"][:80]}') for r in d.get('data',[])]"
```

**Duplicate prevention checklist:**
1. **Search for exact token values** — if you found `rollbarToken: 885495d571...` in config.js, grep your own reports for that token string
2. **Check if the vulnerability class is "designed to be public"** — client-side Rollbar tokens, public RUM keys, Datadog `pub` keys, and Google Analytics IDs are intentionally public. Programs close these as "informative" or "not applicable"
3. **Search for the same endpoint** — `config.js` on SaaS apps is scanned by every researcher. If it's been live for months, someone already reported it
4. **Use session_search to check past conversations** — `session_search query="<program> <finding type>"` before submitting. If you discussed this finding 2 weeks ago and it wasn't submitted, there's a reason

**Patterns that are ALWAYS duplicates (don't submit):**
| Pattern | Why | Example |
|---------|-----|---------|
| Rollbar `post_client_item` token in config.js | Client-side error reporting tokens are public by design | Interseller → closed as duplicate of #3523633 |
| Datadog `pub` RUM keys in CSP | Public Real User Monitoring keys | YNAB's `dd-api-key=pub...` |
| Google Analytics tracking ID | Public analytics identifier | UA-XXXXX-Y in page source |
| CSRF on token-auth APIs | No cookies = no CSRF impact | YNAB catalog endpoints |
| CORS `*` on static/cached pages | Cached CDN response, not API | magic.link with 23-day cache age |

### HackerOne AI Pre-Submission Checker

HackerOne's submission wizard runs an AI review before allowing submission. It checks:

| What it flags | How to handle |
|---------------|---------------|
| Default/placeholder title | Replace with descriptive title before submitting |
| Severity too low | AI may suggest higher severity based on CVSS — accept its recommendation (e.g., AI upgraded "Low" → "High" for token exposure with confirmed PoC) |
| Wrong CWE classification | AI suggests more accurate CWE — accept it (e.g., CWE-200 → CWE-798 for hardcoded credentials) |
| Missing exploitation proof | AI may flag as ineligible without demonstrated impact — provide a working curl PoC showing the token being used successfully |
| Missing required fields | Ensure Asset, Weakness, Severity, Description, and Impact are all filled |

**Report structure that passes AI review:**
- **Title**: Specific, not generic (e.g., "Sensitive Rollbar Access Token Hardcoded in Client-Side JavaScript on app.interseller.io")
- **Severity**: Match CVSS; AI may override your initial assessment
- **Weakness**: CWE-798 for hardcoded credentials, CWE-200 for pure info disclosure without PoC
- **Description**: Include Steps to Reproduce with exact URLs and copy-pasteable curl commands
- **Impact**: Include confirmed exploitation proof (e.g., Rollbar returning `{"err": 0, "result": {"uuid": "..."}}`)

Even `post_client_item` tokens (write-only) are reportable — they allow error injection.

See `references/rollbar-token-injection.md` for the verified PoC payload and CVSS assessment.

### API Submission (Requires Write-Permission Token)

Most API tokens only have read permissions. Before attempting API submission, verify your token has write scope by testing:

```bash
POST /v1/reports?team_handle=<program>
# 200 = write access; 401 = read-only token
```

The correct submission endpoint is `POST /v1/reports?team_handle=<program_handle>`, NOT `/v1/hackers/reports`. The program handle is the slug (e.g., "greenhouse", not "Greenhouse.io").

`h1.py`'s `create_report` method has a known limitation — it tries to call the individual program endpoint (`/hackers/programs/:handle`) which returns 401 for read-only tokens. Use direct curl if the script fails.

### Manual Submission via Web UI

When the API token lacks write permissions, submit via the HackerOne web interface at `https://hackerone.com/<program>/reports/new`.

## Finding Targets

### Method A: security.txt Discovery (Works Without Any API)

The fastest way to find VDP programs when platforms are blocked: check `/.well-known/security.txt` on accessible company websites. Many companies link directly to their HackerOne/Bugcrowd program page:

```bash
for domain in monzo.com wise.com asana.com vercel.com render.com linear.app; do
  code=$(curl -sk --connect-timeout 5 --max-time 8 -o /tmp/sec.txt -w "%{http_code}" "https://$domain/.well-known/security.txt")
  if [ "$code" = "200" ]; then
    echo "=== $domain ==="
    grep -i "hackerone\|bugcrowd\|policy\|bounty\|contact" /tmp/sec.txt
  fi
done
```

Key signals to look for:
- `Policy: https://hackerone.com/<program>` → direct HackerOne program link
- `Contact: https://bugcrowd.com/<program>` → Bugcrowd program
- `Acknowledgments:` or `Hall of Fame:` → active program
- `Contact: mailto:security@...` only → may not have bounty, but still reportable

Successful finds from this method: Asana (Bugcrowd), Render (HackerOne), Linear (VDP), Vercel (VDP), Wise (VDP).

### Method B: Bugcrowd Program Discovery (Cookie Auth)

With valid session cookies (see Bugcrowd Authentication section above), use bc.py:

```bash
export BC_SESSION="<long_jwt_from_browser>"
export BC_CROWD="<session_key_from_browser>"
python3 scripts/bc.py targets
```

This lists ~218 programs with reward ranges and industries. Prefer non-tech industries (retail, hospitality, government) — they get less researcher attention. The `/engagements.json` API returns JSON directly (no scraping needed).

**Target selection heuristics for Bugcrowd:**
- **`scopeRank` is the single best competition indicator.** The `/engagements.json` response includes a `scopeRank` field (integer, typically 1–4). Lower = fewer researchers targeting this program. Rank 1 programs get the least attention — prioritize them first. Rank 4 programs (Okta, Chime, eToro) are heavily hunted. Sort all programs by scopeRank and work top-to-bottom.
- Smaller reward caps ($125-$3,000) → less competitive than $10K+ programs
- Non-tech industries → typically less security maturity
- "Points" as minimum reward → lower researcher interest, easier to stand out
- **Web hosting / domain registrar companies are a distinct high-value class.** Companies like web.com, HostGator, SnapNames, Register.com manage infrastructure across dozens of brands. This creates a unique attack surface: legacy servers (Apache 2.2.3 webmail), multi-brand portals (the same SPA control panel deployed across 50+ domains), Azure Blob/CDN configurations, ASP.NET admin panels, and massive CSP headers revealing full corporate structure. These targets consistently have 7–15 accessible subdomains even when crt.sh is blocked.

### Method C: Manual HackerOne Web Access

### API Endpoint Discovery via Open-Source Code

Many bug bounty targets are built on open-source frameworks or have public GitHub repos. Reading their source code reveals exact API endpoints, required parameters, and authentication flows — saving hours of blind recon.

```bash
# Example: Code.org is fully open source (github.com/code-dot-org/code-dot-org)
TOKEN=$(cat ~/.git-credentials | grep github | cut -d: -f3 | cut -d@ -f1)

# Get routes
curl -s -H "Authorization: token $TOKEN" \
  "https://raw.githubusercontent.com/code-dot-org/code-dot-org/staging/config/routes.rb" \
  | grep -i 'sign_up\|registr\|begin_sign'

# Get controller — reveals exact parameters and flow
curl -s -H "Authorization: token $TOKEN" \
  "https://raw.githubusercontent.com/code-dot-org/code-dot-org/staging/dashboard/app/controllers/registrations_controller.rb"
```

**This revealed the exact multi-step registration flow:**
1. `POST /users/begin_sign_up` — validate email+password (parameter: `user[email]`, `user[password]`)
2. `GET /users/sign_up/finish_student_account` — collect additional info
3. `POST /users` — create account via `PartialRegistration::UserBuilder`

**When to use this:**
- Target is a Rails/Django/Laravel app with public GitHub repo
- You hit 422 errors and need to know exact parameter names
- Registration has multi-step wizards you can't reverse-engineer from HTML
- `respond_to :json` in the controller means the API returns JSON (not HTML), even on errors

### HackerOne API (Working — HTTP Basic Auth, Geo-Blocking Warning)

The HackerOne API (`api.hackerone.com`) works with **HTTP Basic Auth**, even behind restrictive networks. The auth format is critical — many attempts fail because of wrong auth method, not network issues.

**⚠️ CRITICAL: Two Separate Values Required.** The H1 API Token page (https://hackerone.com/settings/api_token/edit) shows a **Token Identifier** AND a **Token Value** — use them as the username and password respectively:

```
curl -u "TOKEN_IDENTIFIER:TOKEN_VALUE" "https://api.hackerone.com/v1/hackers/programs"
```

**Common 401 causes:**
- Using Token Value alone without the Identifier → 401
- Base64-decoding the Token Value thinking it's a `user:pass` pair → 401 (the `+` and `=` characters are just the token format, NOT base64 encoding)
- Using H1 login username instead of the Token Identifier → 401

**⚠️ Chinese IP Geo-Blocking.** H1 API uses Cloudflare. Requests from Chinese IPs (`loc=CN` in `https://api.hackerone.com/cdn-cgi/trace`) may return 401 regardless of credential validity. If ALL tokens (including previously-working ones) return 401, the IP is geo-blocked — test from a non-CN IP first.

The **Token Identifier** is shown alongside the token value on the settings page — it is NOT your H1 login username, NOT your email, and NOT the token itself. You MUST get both from https://hackerone.com/settings/api_token. See `references/h1-api-auth.md`.

**Token storage:** Place in `~/.hermes/.env` as `HACKERONE_API_TOKEN=<token>`. The username is set in the h1.py script (default: environment variable `H1_API_USERNAME` or hardcoded).

**Verified working endpoints:**
| Endpoint | Purpose |
|----------|---------|
| `GET /v1/hackers/programs` | List public programs (supports filters: `offers_bounties`, `submission_state`, `search`) |
| `GET /v1/hackers/me/reports` | My submitted reports |
| `GET /v1/hackers/programs/:handle/structured_scopes` | Program's in-scope assets |

**Important**: `GET /v1/hackers/programs/:handle` (single program lookup) returns 401 with read-only tokens. To find a program by handle, use the list endpoint with filters or search:
```python
# From h1.py
progs = h1.all_programs()
target = next(p for p in progs if p['attributes']['handle'] == 'greenhouse')
```

Use the `h1.py` script (see `scripts/h1.py`) for all API interactions — it handles auth, pagination, filtering, and report submission.

**Target selection via API (preferred over manual):**
```bash
# Find bounty-eligible, open programs (excludes FAANG-level targets)
python3 scripts/h1.py find-targets --limit 20

# Get scopes for a specific program
python3 scripts/h1.py scopes <handle>

# Submit a report (when you have a finding)
python3 scripts/h1.py submit <handle> "Title" "Vuln details..." --severity medium
```

**Token format notes:**
- Tokens can be long hex strings or base64 strings (both formats are valid)
- The `=` suffix on base64 tokens is normal — do NOT strip it
- If 401 on `/v1/me` but 200 on `/v1/hackers/programs`, the token is working — `/v1/me` may require additional permissions

Manual discovery (fallback if API is unavailable):

```bash
# Test program pages directly (many are accessible even when API is blocked)
for program in shopify gitlab snapchat grammarly mapbox monzo; do
  code=$(curl -sk --connect-timeout 5 -o /dev/null -w "%{http_code}" "https://hackerone.com/$program")
  echo "$program → $code"
done

# Also check direct website accessibility
for domain in grammarly.com mapbox.com monzo.com; do
  code=$(curl -sk --connect-timeout 5 -o /dev/null -w "%{http_code}" "https://$domain")
  echo "$domain → $code"
done
```

Successful pattern: find a program via HackerOne web → verify the company's website is accessible → enumerate subdomains → scan. Avoid programs behind Cloudflare (returning 403).

### Target Validation (Before Investing Time)

Run the validation from `references/target-selection.md` before committing to a target. Key signals:
- **200/301/302** on functional subdomains (api, app, auth) → proceed
- **403 on all endpoints** → Cloudflare/WAF, skip
- **000/timeout** → may need VPN, check `references/target-selection.md` heuristics

### GitHub Bounty Issues

```bash
# Search for open bounty-labeled issues
export GITHUB_TOKEN="your_token"
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  "https://api.github.com/search/issues?q=label:bounty+is:issue+is:open+no:assignee&sort=updated&per_page=20"
```

## GitHub Organization-Level Secret Scanning

When traditional client-side recon and Nuclei scanning yield nothing, pivot to searching GitHub organizations of bug bounty companies for accidentally committed secrets.

### Methodology

1. **Find GitHub orgs** for your target companies. Many use their company name directly (`curl -s -H "Authorization: token $TOKEN" -o /dev/null -w "%{http_code}" "https://api.github.com/orgs/<name>"`). Common org names: `vimeo`, `coinbase`, `tinder`, `airtable`, `yelp`, `basecamp`, `automattic`, `mapbox`, `grammarly`, `monzo`, `vercel`, `linear`, `asana`, `brave`, `discourse`, `plaid`, `renderinc`, `underarmour`, `etoro`, `luno`, `verisign`, `magiclabs`, `blockchain`, `zendesk`, `okta`, `chime`, `snapchat`, `getynab`.

2. **Search within orgs using `org:` qualifier** in the GitHub code search API:
   ```bash
   TOKEN=$(cat ~/.git-credentials | grep github | cut -d: -f3 | cut -d@ -f1)
   ORGS="org:vercel+org:snapchat+org:coinbase+org:automattic+org:yelp+org:plaid"
   curl -s -H "Authorization: token $TOKEN" \
     "https://api.github.com/search/code?q=<PATTERN>+NOT+example+NOT+test+NOT+sample+NOT+README+${ORGS}"
   ```

3. **Effective search patterns** (ordered by likelihood of finding real leaks):
   - `rollbarToken`, `rollbarAccessToken` — Rollbar client tokens
   - `sentryDsn`, `SENTRY_DSN` — Sentry error tracking DSNs (real DSNs start with `https://`)
   - `sk_live_` — Stripe live secret keys (sk_test_ is for testing)
   - `"-----BEGIN RSA PRIVATE KEY-----"` — Private keys
   - `DATADOG_API_KEY`, `AWS_ACCESS_KEY_ID` — Cloud service keys
   - `client_secret` — OAuth client secrets
   - `NPM_TOKEN`, `PYPI_TOKEN` — Package registry tokens
   - `filename:.env NOT example NOT sample NOT template` — Committed .env files

4. **Filter aggressively** — always append `NOT example NOT test NOT sample NOT template NOT fixture NOT README` to exclude documentation. Check file paths: `SPCredentials-demo.swift`, `ApiCredentials.tpl`, `key.default.pem`, and `.env.example` are NOT real secrets.

5. **Verify findings** — fetch the raw file and check if the secret is:
   - A placeholder (`%{sentry_dsn}`, `YOUR_API_KEY_HERE`)
   - A dev/bootstrap key (`key.default.pem` whose commit message says "Generate a fresh certificate when starting")
   - Referenced from a build-time credentials class (`ApiCredentials.sentryDSN`) rather than hardcoded
   - In a `.tpl` (template) file that gets filled at build time

6. **Commit history search** — sometimes secrets were committed then removed:
   ```bash
   curl -s -H "Authorization: token $TOKEN" \
     "https://api.github.com/search/commits?q=remove+secret+${ORGS}&sort=committer-date"
   ```

### Expected Results

**Real-world calibration (28 orgs × 10+ patterns, May 2026): 0 exploitable secrets found.** Companies with bug bounty programs almost universally deploy secret scanning (Gitleaks, GitHub Advanced Security, GitGuardian). Secrets are injected at build time, not hardcoded. Small companies (Under Armour, YNAB, OneTrust) have too few public repos to search effectively.

**When this technique IS worth trying:**
- The company recently open-sourced a project (higher chance of uncleaned history)
- The company has 50+ public repos (more surface area)
- You find a `config.js` or credentials file referenced in code that might have a real value in git history
- The target is a startup or mid-size company without a mature security program

**Skip GitHub scanning when:**
- The company has < 10 public repos
- All repos are documentation/demo/example projects
- The company actively uses Gitleaks or similar (check for `.github/workflows/secrets.yml` or `.gitleaks.toml`)

See `references/github-secret-scanning.md` for the full pattern catalog, batch-search commands, and false-positive reference.

## Finding Types Beyond config.js and CORS

When the Interseller/config.js pattern and BitGo/CORS pattern don't reproduce, pivot to these finding types that are common on lower-security-maturity targets:

### 1. Outdated / End-of-Life Server Software

Web hosting companies and legacy infrastructure often run EOL software. These are valid bug bounty findings even without active exploitation — running unsupported software with known CVEs is itself a security issue.

**Detection:**
```bash
curl -skI https://target.com/ | grep -i "^server:"
```

**Reportable signals:**
- Apache 2.2.x (EOL 2017, last update 2010) — especially on Red Hat (RHEL 5 era)
- PHP 5.x (EOL 2018)
- IIS versions without latest patches
- SquirrelMail (EOL 2011, no security updates)
- OpenSSL versions < 1.0.1

**Verification commands:**
```bash
# Check TRACE method (often enabled on old Apache)
curl -sk -X TRACE https://target.com/
# Check for server-status (info disclosure on old Apache)
curl -sk https://target.com/server-status
# Check for directory listing
curl -sk https://target.com/icons/
```

**Real-world example:** `webmail.web.com` runs Apache/2.2.3 (Red Hat) from 2006-2010 era with TRACE method enabled. SquirrelMail paths return 404 (decommissioned) but the vulnerable Apache server still responds. Report as "Outdated/EOL Server Software — Apache 2.2.3 with TRACE enabled."

### 2. ASP.NET Debugging Endpoints

Older ASP.NET applications often expose debugging and diagnostic endpoints:

```bash
# Check for trace.axd (request tracing — may redirect to login)
curl -skI https://target.com/trace.axd
# Check for elmah.axd (error log viewer)
curl -sk https://target.com/elmah.axd
# Check for web.config exposure
curl -sk https://target.com/web.config
```

A 302 redirect to `Login.aspx?ReturnUrl=%2ftrace.axd` confirms the endpoint EXISTS and is just behind authentication — report as "ASP.NET trace.axd Debug Endpoint Exposed." If accessible without auth, severity increases significantly (full request traces including session tokens and POST bodies).

**Real-world example:** `portal.web.com` runs ASP.NET with VIEWSTATE, has `trace.axd` returning 302 to login, and exposes `Login.aspx` with `__VIEWSTATE` + `__VIEWSTATEGENERATOR` form fields.

### 3. Infrastructure Disclosure via Import Maps

Modern SPAs using SystemJS module loading expose an `import-map.json` that lists every micro-frontend and its CDN origin:

```bash
curl -sk https://app.target.com/import-map.json | python3 -c "
import sys, json, re
data = json.load(sys.stdin)
domains = set(re.findall(r'https?://([^/]+)', str(data)))
for d in sorted(domains): print(f'  {d}')
"
```

This can reveal internal service hosts, CDN origins, and micro-service architecture. Combine with CSP header analysis for a complete infrastructure map.

**Real-world example:** `app.web.com/import-map.json` had 155 entries referencing `assets.mywebsitebuilder.com` and `smart-blog.{brand}`. Combined with `app.hostgator.com` CSP exposing 50+ Newfold Digital brands (Bluehost, Register.com, NetworkSolutions, etc.).

### 4. API Gateway Stack Trace Exposure (Web Hosting Pattern)

Web hosting companies running shared infrastructure across brands often deploy API gateways on `app-gateway.<brand>.com`. When these gateways are misconfigured, they return Node.js/Cloudflare Workers stack traces on every request:

```bash
curl -sk https://app-gateway.bluehost.com/
# Response: TypeError: Invalid URL string.
#     at handleBackendRequest (index.js:7303:29)
#     at handleRewriteRequest (index.js:7278:34)
```

**This is a systemic pattern:** the same error appears across ALL brands in the corporate family. Check all `app-gateway` subdomains:
- app-gateway.bluehost.com
- app-gateway.hostgator.com
- app-gateway.networksolutions.com
- app-gateway.register.com

**Report as:** "Server-Side Stack Trace Exposure" under `Sensitive Data Exposure → Visible Detailed Error/Debug Page → Detailed Server Configuration` (VRT priority 4).

The stack trace reveals:
- Technology stack (Node.js, Cloudflare Workers)
- Internal function names and file structure
- Exact line numbers enabling targeted attacks
- The `handleRewriteRequest` function suggests URL rewriting — if user-controllable, may lead to SSRF

**Verification:** test multiple paths (`/`, `/api`, `/api/v1`, `/health`) and different query params — all should return the same stack trace. Report as systemic (all gateways) for higher impact.

### 5. Subdomain Takeover — S3+CloudFront Missing Origin\n\nWhen a subdomain is fronted by CloudFront with an S3 origin that no longer exists, every request returns HTTP 404 with `x-cache: Error from cloudfront`:\n\n```bash\ncurl -skI https://update.target.com/\n# HTTP/2 404\n# server: AmazonS3\n# x-cache: Error from cloudfront\n```\n\n**Verification checklist:**\n- All paths return 404 (not just `/`) — confirms the BUCKET is missing, not just a page\n- `server: AmazonS3` confirms S3 origin\n- `x-cache: Error from cloudfront` confirms CloudFront can't reach origin\n- `x-amz-cf-pop` header confirms CloudFront distribution is active\n- HTTP (port 80) redirects to HTTPS via CloudFront (`Location: https://...` + `X-Cache: Redirect from cloudfront`)\n\n**This is a valid finding even without claiming the bucket.** Report under `Server Security Misconfiguration → Misconfigured DNS → Subdomain Takeover` (VRT priority 3). The impact is content hijacking + cookie theft (cookies scoped to parent domain).\n\n**DNS tools may be unavailable on Pi** (no `dig`/`host`/`nslookup`). The HTTP response headers alone are sufficient evidence — the 404 + S3 server + CloudFront error cache header is a definitive signal.\n\n### 6. Azure Blob Storage NotFound Pattern

When `config.js` returns an Azure XML error instead of a JS file or SPA page, the CDN is misconfigured:

```xml
<?xml version="1.0" encoding="utf-8"?>
<Error><Code>BlobNotFound</Code><Message>The specified blob does not exist.</Message></Error>
```

This is NOT a subdomain takeover (the SPA still renders for other paths), but it IS a configuration weakness. The blob was likely deleted but the import reference remains. Report as "CDN Misconfiguration — Missing Static Asset on Azure Blob Storage."

### 8. WADL API Discovery via OPTIONS (Jersey/JAX-RS apps)

Java REST APIs built with Jersey (JAX-RS) expose their full API schema via WADL when you send an OPTIONS request. This reveals ALL endpoints, parameters, and data models — including authenticated endpoints you wouldn't find through normal browsing.

```bash
# Discover WADL
curl -sk -X OPTIONS "https://target.com/rest/whois" | head -20
# Content-Type: application/vnd.sun.wadl+xml

# Get full WADL with all resources (including authenticated)
curl -sk "https://target.com/rest/application.wadl?detail=true"

# Get XSD data models
curl -sk "https://target.com/rest/application.wadl/xsd0.xsd"
```

**The WADL reveals authenticated endpoints that you'd never discover through normal recon** (e.g., `/rest/authenticated/domains`). Even if the endpoints are properly protected, the WADL itself is a finding — it maps the entire API attack surface.

**Real-world example:** Verisign WHOIS REST API (`webwhois.verisign.com`). OPTIONS on `/rest/whois` returned WADL exposing `/rest/authenticated/domains` and `/rest/authenticated/domains_thick_lookup` — authenticated domain lookup endpoints that weren't discoverable through any other method.

**WADL signal:** Jersey `generatedBy` version (`3.1.11`) in the WADL tells you the exact framework version, enabling targeted vulnerability research against known Jersey issues.

### 9. GraphQL Field Suggestion Enumeration (Apollo Server)

When Apollo Server has `introspection: false` but `fieldSuggestions` is left at default (enabled), the server returns "Did you mean [realField]?" in validation errors. This effectively bypasses introspection disable — iterate through common field names to enumerate the full schema (queries, mutations, input types, enum values).

**Detection:**
```bash
curl -sk -X POST 'https://target.com/graphql' \
  -H 'Content-Type: application/json' \
  -d '{"query":"{ usr { id } }"}'
# Response: "Cannot query field 'usr'. Did you mean 'user'?"
```

**Enumeration workflow:**
1. Send deliberately misspelled field name → get suggestion with real name
2. Iterate through common field names for queries, mutations, inputs
3. Use known field names in queries with wrong sub-fields → get sub-field suggestions
4. Enumerate mutation input types by providing wrong field names → "Field X of required type Y was not provided"

**Real-world result** (community.svc.ui.com — Ubiquiti): full schema enumerated including all queries (userSelf, stories, questions, tags), all mutations (login, createQuestion, createComment, upvote, follow), and complete input type structures (LoginInput with token/redirectUrl/codeVerifier).

**Remediation**: `ApolloServer({ introspection: false })` — Apollo Server 4 disables field suggestions by default only when `NODE_ENV=production`. Explicitly set `includeStacktraceInErrorResponses: false`.

See `references/graphql-field-suggestion.md` for the complete technique guide.\n\n### 10. Blind SSRF via Image CDN Upload-by-URL

Image CDNs like Cloudinary support uploading images by providing a URL (`/image/upload/v1/test?url=http://...`). If the CDN fetches from internal/private IPs, this is blind SSRF — useful for port scanning, hitting internal APIs, and accessing cloud metadata.

```bash
# Test Cloudinary upload-by-URL with internal IP
curl -sk "https://res.cloudinary.com/<CLOUD_NAME>/image/upload/v1/test?url=http://169.254.169.254/latest/meta-data/"

# Port scanning via response size/timing differences
for port in 80 443 22 8080 6379; do
  curl -sk "https://res.cloudinary.com/<CLOUD_NAME>/image/upload/v1/test?url=http://127.0.0.1:$port/" \
    -o /dev/null -w "port $port: %{http_code} %{size_download}b %{time_total}s\n"
done
```

**Key signals:**
- All responses return images — the CDN encodes whatever it fetched as WEBP/PNG
- Different response sizes/timing for different ports = port scan confirmed
- Cloud metadata endpoints return placeholder images (can't read non-image content)
- **The `demo` cloud is public — test on the actual Bugcrowd program's cloud name**

**VRT category:** `Server Security Misconfiguration → Server-Side Request Forgery (SSRF)` (P3-P4).

When deeper findings aren't available, information disclosure patterns provide quick P5 submissions:

**JSESSIONID Cookie Hostname Leak (Java Apps):**
```bash
curl -skI https://app.target.com/ | grep Set-Cookie
# JSESSIONID=XXXX.webwhoisapp2.prod-wwhois.va3.vrsn.com
```
Java app servers append internal hostname/environment/DC to session cookies. Rotate through multiple requests to enumerate all backend servers behind a load balancer.

**SAML SSO Configuration Exposure:**
When pages auto-submit SAML forms, decode the Base64 SAMLRequest from the HTML:
```bash
curl -sk https://target.com/authenticated/ | grep -oP 'SAMLRequest" value="[^"]+"'
# Base64-decode to reveal: SSO server URL, realm, broker, technology (Keycloak pattern: /auth/realms/)
```

**CSP Infrastructure Mapping:**
```bash
curl -skI https://target.com/ | grep -i 'content-security-policy' | grep -oP '[a-zA-Z0-9.-]+\.s3\.amazonaws\.com|[a-zA-Z0-9.-]+\.(dev|internal|local)'
```
CSP headers often list internal S3 buckets, staging domains (`.bany.dev`), and CDN origins.

See `references/info-disclosure-patterns.md` for full techniques, real-world examples (YNAB staging, Verisign WHOIS), and reporting templates.

### 10. GraphQL Field-Suggestion Schema Enumeration (Apollo Server)

When Apollo Server has `introspection: false` but `fieldSuggestions` remains enabled (default outside production), attackers can enumerate the full schema via "Did you mean?" error responses. See `references/graphql-field-suggestion-enum.md` for the complete technique with worked examples.

**Quick detection:**
```bash
curl -sk -X POST 'https://target/graphql' \
  -H 'Content-Type: application/json' \
  -d '{"query":"{ usr { id } }"}'
# "Did you mean \"user\"?" → suggestions enabled → enumerable
```

**Real-world**: Ubiquiti community.svc.ui.com — 6 Query types, 11 Mutations, 6 Input types fully enumerated. Report submitted as CWE-200.

- Apache 2.4.x with latest patches → modern, not reportable
- `trace.axd` returning 404 (not 302) → endpoint doesn't exist
- `import-map.json` returning 404 or HTML → no exposure
- CORS `*` on pages with `age:` > 86400 (1 day) → cached static content, skip

**These are non-negotiable.** Violating them is illegal in most jurisdictions.

1. **Only scan targets in scope** — check each program's policy page for allowed domains
2. **Rate limit aggressively** — max 5 concurrent requests, 1 req/sec per host
3. **No automated exploitation** — the pipeline identifies POTENTIAL issues, never exploits them
4. **Respect out-of-scope exclusions** — read the program brief before scanning
5. **Never scan without authorization** — VDP/Bug Bounty program participation IS your authorization
6. **Credentials in findings** — if you find exposed `.env` or config files with real credentials, STOP and report immediately; do not test the credentials

## Pitfalls

- **DNS resolves but HTTPS returns 000.** When `getent hosts` returns IPs but `curl` times out with exit code 000, outbound TCP port 443 is being silently dropped by a firewall/proxy. This is a network policy issue — not a tool bug. Ping (ICMP) and DNS (UDP 53) may work fine even when HTTPS is blocked. Run through the diagnostic checklist in `references/infrastructure-healthcheck.md` before assuming a target is unreachable.
- **Nuclei v3.8.0 flag changes.** `-max-matches-per-template` is REMOVED entirely (no `-mms` replacement — verified May 2026). `-update-directory` is removed — use `-t` to point to template dir at scan time or `-ud` to update default cache. To update templates in a custom directory, use `git pull` inside the templates repo instead of `nuclei -ut`.
- **Nuclei template subdir names in v3.8.0.** Under `http/`, the key directories are: `cves` (not `cve`), `exposed-panels` (not `panels`), `default-logins`, `exposures`, `misconfiguration`, `technologies`, `takeovers`, `vulnerabilities`, `fuzzing`, `miscellaneous`. Always `ls nuclei-templates/http/` to verify before running scans.
- **GitHub downloads work without mirror from this Pi.** Direct `curl -sL https://github.com/...` succeeds for releases and raw content. No ghproxy.net needed for nuclei binaries or template repos.
- **ProductHunt submission page uses Cloudflare Turnstile and is NOT automatable.** CF `Just a moment...` challenge with `cType: interactive` blocks headless browsers. This applies to `producthunt.com/posts/new` specifically — manual browser only.
- **Fine-grained PATs can't create cross-account PRs.** Use the GitHub compare UI link as fallback: `https://github.com/<upstream>/<repo>/compare/main...<fork_user>:main`
- **Bug bounty platforms require CAPTCHA + email verification for registration.** This cannot be automated.
- **Don't scan too fast.** Getting IP-banned from crt.sh or urlscan.io mid-scan will block future reconnaissance for hours.
- **Catch-all servers produce false positives.** Always run `filter_domains.py` before scanning. In practice, 40-80% of "live" subdomains are catch-all.
- **Major corporations rarely yield automated findings.** See `references/target-selection.md` for the KAYAK case study. Start with mid-tier VDP programs for initial wins.
- **`.pem`/`.key` files named `default`, `dev`, or found via RSA private key search are usually bootstrap keys.** Check the commit message before reporting. If the commit says "Generate a fresh certificate when starting", the key is a development convenience that gets replaced with a real cert at runtime. It has sat in the repo for years (often since initial commit) because no attacker can use it — the real production key is injected elsewhere. Example: Automattic/wp-calypso `config/server/key.default.pem` was added in 2018 with commit "feat(server) Generate a fresh certificate when starting." Similarly, files referencing `ApiCredentials.sentryDSN` or `SPCredentials.secret` in iOS/Android Swift/Kotlin code are NOT hardcoded secrets — the real values come from build-time injection via CI. The repo only contains the property name, not the value.\n- **SPA/Next.js sites return 200 on every path.** A 200 on `.git/config`, `.env`, or any arbitrary path does NOT indicate file exposure when the target is a Next.js/Vercel/Render SPA. These frameworks serve the main app HTML as a fallback for any unknown route (catch-all routing). Always verify by checking if the response body contains actual config content vs. an HTML page. Check Content-Type header — real git config is `text/plain`, not `text/html`. Key indicators: response contains `<script src="/_next/` or `__NEXT_DATA__` → false positive from SPA catch-all.
- **vulnscan.py open-redirect false positives on SPAs.** When an SPA returns 200 on every query parameter, vulnscan.py flags every param (`?q=`, `?search=`, `?s=`) as an open redirect. Verify: check if the response has a `Location:` header (`curl -skI`) — if not, it's just the SPA reflecting the URL in its own page, not a redirect. Example: YNAB (app.ynab.com) flagged 12+ params as open redirects but all returned 200 with no Location header — all false positives.
- **CORS `*` on static marketing pages is NOT a finding.** Only report CORS wildcards on API endpoints that handle authenticated data. Check `age:` header — if it's days/weeks old, it's cached static content. Check the response body — `<html>` with marketing content = skip, even if Origin reflection is present (Cloudflare caches CORS headers as part of the cached response). Examples: magic.link had `Access-Control-Allow-Origin: *` with `age: 2014841` (23 days); app.bluehost.com reflected `Origin: https://evil.com` back in the CORS response but with `age: 4496145` (52 days, `cf-cache-status: HIT`, Azure Blob `x-end-point`) — both false positives from cached static SPA shells.


- **SFCC SiteImpex-Status returning 200 is NOT exploitable.** Salesforce Commerce Cloud's `/on/demandware.store/Sites-Site/default/ViewSiteImpex-Status` may return HTTP 200 but the response body is an `AMLogin` template — authentication is still required. HTTP code alone is not proof of access. Example: Under Armour returned 200 with `<!-- Template Name: application/AMLogin -->` body.
- **Bugcrowd editor mangles pipe tables and HTML.** The Bugcrowd description editor drops `|` separators in markdown tables and preserves stray HTML tags (`<br>`, `</b>`, `<script>`). Use arrow-bullet lists (`- Field → Value`) instead of tables. Never paste HTML. See `references/bugcrowd-submission-format.md`. Subdomains of the company name may be out of scope. Example: "Web.com Bug Bounty" only covers bluehost.com, networksolutions.com, hostgator.com. Reports on webmail.web.com, portal.web.com, app.web.com will be rejected.
- **Check scope BEFORE deep-diving.** Finding a vulnerability on an out-of-scope subdomain is wasted effort. app.bluehost.com CORS with Raygun API key + Facebook App ID leakage was fully confirmed but couldn't be submitted because the webdotcom program scope is only www.bluehost.com/www.hostgator.com/www.networksolutions.com. Always verify availableTargets before investing time in exploitation.
- **Rollbar client-side tokens are NOT valid findings.** Programs treat them as "informative" — Rollbar `post_client_item` tokens are designed to be publicly accessible for browser-based error reporting. The Greenhouse program explicitly closed Interseller report #3736780 as duplicate of #3523633, stating: "client-side Rollbar tokens are designed to be publicly accessible... does not constitute a meaningful security vulnerability." Do NOT submit config.js token findings without first checking if they are public-by-design error reporting tokens (Rollbar, Sentry DSN, Datadog RUM).
- **CSP `report-uri` with Datadog `dd-api-key=pub...` is NOT a finding — public RUM keys.**
- **`execute_code` f-string shell vars**: use doubled braces `${{code}}`. Prefer `terminal()` for complex shell.
- **MUI/React forms are NOT fillable via simple `input[aria-label]` selectors in CDP.** The React hydration may not have completed, or MUI renders `<input>` elements deeply nested inside wrapper divs. Use `document.querySelectorAll('input')` to enumerate all inputs first, check if the DOM is actually populated (>200 elements means hydrated). If `document.querySelectorAll('input').length === 0`, the SPA hasn't rendered yet — wait longer or switch to a server-rendered target.
- **Remote browser CDP works for lightweight pages but NOT heavy SPAs.** GitHub signup loaded in ~3s via CDP WebSocket on the 192.168.1.12 remote browser. But MyFitnessPal (Next.js), Bluehost (CF + heavy SPA), and Bugcrowd signin (Okta OIDC) all timed out. The CDP approach is viable but only for server-rendered or light-JS pages. Before investing time: test with `curl` to gauge page weight — if `curl` returns mostly JS chunks (`<script>` tags), skip the browser automation.
- **SSH key auth to remote machine can break silently.** When `ssh -o BatchMode=yes 192.168.1.12 'echo OK'` returns "Permission denied (publickey)", the key has been removed from the remote's authorized_keys or the key pair was regenerated. Fix: `ssh-copy-id sean@192.168.1.12` from a working terminal. The autossh tunnel for CDP (localhost:9223→remote:9222) also breaks when SSH auth fails — check with `systemctl --user status autossh-chrome-cdp-tunnel`. See `references/infrastructure-healthcheck.md` for full diagnostic checklist.
- **Code.org Rails CSRF always returns 422 with empty body** when POSTing to `/users/begin_sign_up` from Python urllib. The response is ~0.005s (framework-level rejection, not controller). The controller does `skip_before_action :clear_sign_up_session_vars` but `request.country_code` assignment and `require_no_authentication` may trigger rejection. Solution: use the CDP browser to complete the JS-driven account_type selection first, then POST from the same browser session.
- **Under Armour account/create page returns 404** (Next.js error boundary). The site has no web-based registration — account creation is likely mobile-app-only.
- **Python `urllib` can succeed where `curl` times out on POST to API endpoints.** When `curl` hangs on POST requests (especially to Heroku/Rails APIs behind Cloudflare), switch to Python's `urllib.request.urlopen()` with explicit timeouts. The Python stdlib HTTP stack has different timeout/failure behavior and can return responses (including error codes like 422) in 2-3 seconds where curl hangs indefinitely. Wrap in try/except for HTTPError to capture response bodies on non-2xx status codes. Example: YNAB password reset API (`/api/v1/catalog?operation_name=initiatePasswordReset`) returned 422 via Python in 2s while curl timed out after 15s every attempt.
- **Traditional web app (non-SPA) hunting requires different recon techniques.** See `references/traditional-web-app-recon.md` for CMS fingerprinting (WordPress, Rails, Django), form-based endpoint discovery, security.txt verification, and platform-specific vulnerability patterns.
- **SAML SSO Configuration in HTML Auto-Submit Forms.** When a page auto-submits a SAML authentication form, the SAMLRequest contains the internal SSO server URL, realm, and broker name. Decode the Base64 value to extract internal infrastructure details. Keycloak servers are identified by the `/auth/realms/` URL pattern.
- **CSRF on API-first (token-auth) apps is a dead end.**
- **Cloudflare Error 1009 is harder than the JS Challenge.** Error 1009 ("Access denied") means Cloudflare has flagged the IP at a level that blocks real browsers too, not just curl. Page title: "Access denied | Cloudflare". Distinct from `cf-mitigated: challenge` (which browsers can solve). If you get Error 1009 even through the browser tool, cross the target off — only a residential proxy works. Seen on: hostgator.com.br (May 2026).
- **Catalog-style API fuzzing finds hidden operations.** When an API endpoint takes an `operation_name` parameter (e.g., `/api/v1/catalog?operation_name=loginUser`), brute-force common names: `loginUser`, `createUser`, `forgotPassword`, `resetPassword`, `updatePassword`, `verifyEmail`, `confirmAccount`, `validateSession`, `refreshToken`. Valid operations return domain-specific errors (`"user_not_found"`); invalid ones return `"unknown operation_name"`. This revealed YNAB's undocumented `resetPassword` endpoint — not listed in any docs or form HTML.
- **Rate limiting mimics captcha bypass.**
- **Catalog-style API fuzzing finds hidden operations.** When an API endpoint takes an `operation_name` parameter (e.g., `/api/v1/catalog?operation_name=loginUser`), brute-force common names: `loginUser`, `createUser`, `forgotPassword`, `resetPassword`, `updatePassword`, `verifyEmail`, `confirmAccount`, `validateSession`, `refreshToken`. Valid operations return domain-specific errors (`"user_not_found"`); invalid ones return `"unknown operation_name"`. This revealed YNAB's undocumented `resetPassword` endpoint — not listed in any docs or form HTML.
- **Rate limiting mimics captcha bypass.** When `X-Forwarded-For: 127.0.0.1` appears to bypass a captcha and return real data, it's usually just a fresh request before the rate limit kicked in. The `userError` vs `success` response difference is rate-limiting behavior, not captcha bypass. Always verify by alternating with/without the header multiple times — if the \"bypass\" works inconsistently, it's rate limiting. If the API sets no `Set-Cookie` headers and uses token-based authentication (JWT in response body, not httpOnly cookies), CSRF has zero exploitable impact even if the CSRF token is absent. The browser won't attach credentials to cross-origin requests. Before pursuing a CSRF finding: (1) check response headers for `Set-Cookie`, (2) if none exist, the endpoint doesn't use cookie auth → CSRF is irrelevant, (3) move on. This is NOT a reportable finding — no program will accept it. Example: YNAB catalog endpoints (`loginUser`, `initiatePasswordReset`) both processed requests without CSRF tokens but returned zero cookies — pure token-auth, no CSRF impact.
- **`execute_code` f-string escaping for shell commands.** When using `execute_code` to run shell commands inside f-strings, shell variables like `$code` or `${code}` get interpreted as Python f-string placeholders. Use doubled braces `${{code}}` for shell variable substitution, or prefer `terminal()` tool directly for complex multi-line shell commands. This is a Hermes Agent tool quirk, not a bash issue.
- **YNAB staging login: CSRF is in `<meta>` tag, not form input.** The CSRF token lives in `<meta name="csrf-token" content="...">`. The `_ynab_api_session` cookie is set automatically on first page load. Login requires `Content-Type: application/x-www-form-urlencoded` with `request_data[email]` and `request_data[password]` params. `user_not_found` (401) means the account doesn't exist on THAT environment — staging and production are separate databases.
- **Account registration automation: when it fails, pivot to manual.** Every Bugcrowd program has at least one blocker (Castle anti-fraud, reCAPTCHA, Cloudflare JS challenge, or heavy SPA). The fastest path to authenticated testing: have the user register manually from their browser (clean IP, real fingerprint), then share credentials. This 30-second user action unblocks hours of automated IDOR testing.