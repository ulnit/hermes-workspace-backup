# GitHub Organization Secret Scanning — Reference

Quick-reference for searching GitHub orgs of bug bounty companies for accidentally committed secrets.

## Token Setup

```bash
# Extract GitHub PAT from git credential store
TOKEN=$(cat ~/.git-credentials | grep github | cut -d: -f3 | cut -d@ -f1)

# Verify token works (5000 req/hr for free accounts)
curl -s -H "Authorization: token $TOKEN" "https://api.github.com/rate_limit" | \
  python3 -c "import sys,json; d=json.load(sys.stdin); print(d['rate']['remaining'])"
```

## Known Working GitHub Orgs (Bug Bounty Companies)

These org names were verified to exist (HTTP 200) and belong to companies with bug bounty programs:

**HackerOne:** `vimeo`, `coinbase`, `tinder`, `airtable`, `yelp`, `basecamp`, `automattic`, `mapbox`, `grammarly`, `monzo`, `vercel`, `linear`, `asana`, `brave`, `discourse`, `matomo-org`, `plaid`, `renderinc`, `snapchat`

**Bugcrowd:** `underarmour`, `etoro`, `luno`, `verisign`, `magiclabs`, `blockchain`, `zendesk`, `okta`, `chime`, `getynab`

## Search Commands

### 1. Check if an org exists
```bash
curl -s -H "Authorization: token $TOKEN" -o /dev/null -w "%{http_code}" \
  "https://api.github.com/orgs/<orgname>"
# 200 = exists, 404 = not found
```

### 2. Single org, single pattern
```bash
curl -s -H "Authorization: token $TOKEN" \
  "https://api.github.com/search/code?q=<pattern>+org:<orgname>&per_page=5" | \
  python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('total_count',0))"
```

### 3. Multi-org batch search (recommended)
```bash
ORGS="org:vimeo+org:coinbase+org:tinder+org:airtable+org:yelp+org:basecamp+org:automattic+org:mapbox+org:grammarly+org:monzo+org:vercel+org:linear+org:asana+org:brave+org:discourse+org:plaid+org:renderinc+org:underarmour+org:etoro+org:luno+org:verisign+org:magiclabs+org:blockchain+org:zendesk+org:okta+org:chime+org:snapchat"

curl -s -H "Authorization: token $TOKEN" \
  "https://api.github.com/search/code?q=<pattern>+NOT+example+NOT+test+NOT+sample+NOT+template+NOT+README+${ORGS}&per_page=10" | \
  python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f'Total: {data.get(\"total_count\",0)}')
for item in data.get('items', [])[:10]:
    print(f'  [{item[\"repository\"][\"full_name\"]}] {item[\"path\"]}')
"
```

### 4. Commit history search
```bash
curl -s -H "Authorization: token $TOKEN" \
  "https://api.github.com/search/commits?q=<pattern>+${ORGS}&per_page=5&sort=committer-date"
```

## Search Pattern Catalog

| Pattern | What it finds | Real vs False |
|---------|---------------|---------------|
| `rollbarToken` | Rollbar client tokens | Rarely real — most BB companies inject at build time |
| `rollbarAccessToken` | Rollbar access tokens | Same as above |
| `sentryDsn NOT example NOT test language:swift` | Sentry DSNs in iOS apps | Mostly `ApiCredentials.sentryDSN` references, not values |
| `sk_live_ NOT example` | Stripe live secret keys | Almost always in docs/examples for BB companies |
| `"-----BEGIN RSA PRIVATE KEY-----"` | Private keys | Check commit message — if "Generate fresh certificate", it's a dev bootstrap key |
| `DATADOG_API_KEY` | Datadog API keys | `pub` prefix = public RUM key, not a secret |
| `AWS_ACCESS_KEY_ID` | AWS credentials | Mostly in CI scripts referencing env vars, not hardcoded |
| `client_secret NOT example` | OAuth client secrets | Often in config templates or documentation |
| `filename:.env NOT example NOT sample NOT template` | Committed .env files | Almost all are .env.example or .env.template |
| `NPM_TOKEN NOT example` | NPM publish tokens | Usually in CI workflow files using `${{ secrets.NPM_TOKEN }}` |

## False Positive Patterns (Do NOT Report)

1. **Template files**: `ApiCredentials.tpl`, `*.demo.swift`, `.env.example` — contain placeholders, not real values
2. **Build-time references**: `ApiCredentials.sentryDSN`, `BuildConfig.SENTRY_DSN` — value injected by CI, not in repo
3. **Dev bootstrap keys**: `key.default.pem`, `key.dev.pem` — check commit message for "generate fresh certificate when starting"
4. **Public RUM keys**: `dd-api-key=pub...` in CSP headers — Datadog Real User Monitoring keys are public by design
5. **Documentation examples**: paths containing `example/`, `docs/`, `README` — always exclude with `NOT` qualifiers
6. **Secret scanner configs**: `.gitleaks.toml`, `.github/workflows/secrets.yml` — the company is actively scanning for leaks

## Real-World Calibration

**May 2026 session**: 28 orgs × 10+ patterns = **0 exploitable secrets found**.

- Big tech (Vercel, Snapchat, Coinbase, Automattic): Gitleaks + GitHub Advanced Security in CI — no leaks
- Mid-size (Yelp, Plaid, Brave, Chime): Secret scanning in place, build-time injection
- Small (Under Armour, YNAB, OneTrust, Luno): Too few public repos (< 10) to search effectively

**Conclusion**: GitHub org secret scanning is a low-yield technique for bug bounty companies. It's worth a quick pass (10-15 minutes) but don't invest hours. The Interseller config.js pattern (manual client-side recon) remains the higher-yield approach.