# Bugcrowd Manual Submission Template

This is the format that consistently works for Bugcrowd submissions (3/3 success). The user copies these fields into their browser at `https://bugcrowd.com/engagements/<slug>/submissions/new`.

## Template Format

```
**提交地址：** https://bugcrowd.com/engagements/<slug>/submissions/new

| 字段 | 值 |
|------|-----|
| **Title** | `<specific descriptive title>` |
| **Target** | `<hostname from scope>` |
| **VRT** | `<Bugcrowd VRT category — user selects from dropdown>` |
| **Severity** | `<Low / Medium / High / Critical>` |
| **Bug URL** | `<https://host/path>` |

### Description（复制粘贴）

\`\`\`
## Summary
...

## Steps to Reproduce
1. Step 1 with curl command
...

## Impact
...

## Remediation
...
\`\`\`
```

## Examples That Worked

### Example 1: CORS Misconfiguration (BitGo)
- Title: `CORS Misconfiguration - Wildcard Origin on Mobile API Backend`
- Target: `BitGo Platform Access Mobile App (Android)`
- VRT: `Server Security Misconfiguration → Unsafe Cross-Origin Resource Sharing`
- Severity: Medium

### Example 2: Outdated Server Software (web.com)
- Title: `End-of-Life Apache 2.2.3 Server with TRACE Method Enabled on webmail.web.com`
- Target: `webmail.web.com`
- VRT: `Server Security Misconfiguration → Use of Outdated/Unmaintained Software`
- Severity: Medium

### Example 3: ASP.NET Debug Endpoint (web.com)
- Title: `ASP.NET Trace.axd Debugging Endpoint Exposed on portal.web.com`
- Target: `portal.web.com`
- VRT: `Server Security Misconfiguration → Debug Endpoint Exposure`
- Severity: Low-Medium

### Example 4: Gateway Stack Trace Exposure (Bluehost via web.com program)
- Title: `Server-Side Stack Trace Exposure on Bluehost API Gateway (app-gateway.bluehost.com)`
- Target: `https://www.bluehost.com/` (⚠️ ONLY this — web.com program scope ≠ web.com)
- VRT: `Sensitive Data Exposure → Visible Detailed Error/Debug Page → Detailed Server Configuration`
- Severity: Low-Medium (Priority 4)
- Note: The same error appeared across all 4 gateways (bluehost, hostgator, networksolutions, register.com) — reported as systemic

### Example 5: Subdomain Takeover — S3+CloudFront (SnapNames)
- Title: `Subdomain Takeover — update.snapnames.com Points to Non-Existent S3 Bucket`
- Target: `https://snapnames.com/` (id: e89adc5f-c7b5-4e33-9cbc-b0d256db24b5)
- VRT: `Server Security Misconfiguration → Misconfigured DNS → Subdomain Takeover` (id: subdomain_takeover)
- Severity: Medium (Priority 3)
- Detection: HTTP 404 + `server: AmazonS3` + `x-cache: Error from cloudfront` on all paths
- Note: CloudFront+S3 with missing origin. All paths (`/`, `/config.js`, `/api`) return 404 — consistent missing bucket. Report mentions cookie scoping risk (.snapnames.com parent domain).

## ⚠️ CRITICAL: Verify Scope Before Writing Reports

Program names on Bugcrowd do NOT match their actual scope. Always check `availableTargets` from the submission edit page:

1. Create a draft at `https://bugcrowd.com/engagements/<slug>/submissions/new`
2. Open edit page → F12 → find `data-react-props` with `availableTargets`
3. Match finding to an available target BEFORE writing the report

**Example:** "Web.com Bug Bounty" only covers bluehost.com, networksolutions.com, hostgator.com. The Apache EOL and ASP.NET reports were written for webmail.web.com and portal.web.com — both out of scope.

## ⚠️ Bugcrowd Editor Formatting (CRITICAL)

Bugcrowd's rich text editor **mangles markdown**. Observed failures:

| What you write | What Bugcrowd renders |
|---------------|----------------------|
| Markdown pipe tables (`\| a \| b \|`) | `ab` — pipe separators eaten, columns concatenated |
| HTML tags in description | Stray `<br>` `<script>` `</b>` artifacts from copy-paste |
| Nested code blocks inside markdown | Broken layout, stray characters |
| XML snippets | Tags may be stripped or corrupted |

**DO use these safe formats:**
- **Tables** → bullet lists with `→` arrows: `- Item → Value`
- **Code blocks** → indented plain text, not fenced
- **Bold** → `**text**` (not `<b>`)
- **Line breaks** → blank lines (not `<br>`)

Template for Impact section (safe format):
```
- App server hostnames with DC codes → Maps internal network topology
- Internal vrsn.com domain → Reveals internal naming convention
- Keycloak SSO URL + realm → Identifies SSO technology for targeted attacks
```

**DO NOT use:**
- Pipe tables (`| a | b |`) — will break
- HTML tags (`<br>`, `<b>`, `<script>`, `</b>`) — will appear as raw text
- Fenced XML blocks — may be corrupted

## Report Content Guidelines

- **Always include copy-pasteable curl commands** in Steps to Reproduce
- **List specific CVEs** when reporting outdated software
- **Include actual HTTP response snippets** (Server header, Allow header, etc.)
- **Keep reports in English** — Bugcrowd triagers work in English
- **Save to `~/bbtools/reports/<target>-<finding>.md`** before giving to user