# Fresh Bugcrowd Targets (June 2026)

Targets discovered June 1, 2026 from Bugcrowd `/engagements.json` API. All are `scopeRank` 1-2 (less researcher attention), high reward caps, and NOT yet scanned.

## Priority Targets (by reward)

| # | Program | Max Reward | scopeRank | Industry | Status |
|---|---------|-----------|-----------|----------|--------|
| 1 | Zendesk | $50,000 | 2 | SaaS | NOT SCANNED |
| 2 | Fireblocks | $12,000 | 1 | Crypto | NOT SCANNED |
| 3 | Blockchain.com | $10,000 | 2 | Crypto | NOT SCANNED |
| 4 | Bitso | $7,500 | 2 | Finance | NOT SCANNED |
| 5 | Moovit | $7,000 | 1 | Transit | NOT SCANNED |
| 6 | BitGo Mobile Apps | $4,500 | 1 | Crypto | NOT SCANNED |
| 7 | Magic Labs | $3,000 | 1 | Web3 | NOT SCANNED |

## Discovery Commands

```bash
# Fetch all programs (paginated)
for offset in $(seq 0 24 240); do
  curl -s --max-time 10 -b ~/bbtools/bc_cookies.txt \
    "https://bugcrowd.com/engagements.json?limit=24&offset=$offset"
done | python3 -c "
import json, sys
seen = set()
for line in sys.stdin:
    try:
        data = json.loads(line)
        for e in data.get('engagements', []):
            name = e.get('name','')
            if name not in seen:
                seen.add(name)
                print(f'{name} | {e.get(\"rewardSummary\",{}).get(\"maxReward\",\"?\")} | SR={e.get(\"scopeRank\",\"?\")} | {e.get(\"industryName\",\"?\")}')
    except: pass
"
```

## Already Scanned (Exclude These)

Programs already scanned with nuclei (142 ultra + 977 focused templates, 0 findings on all):
- Kayak (all subdomains)
- Render.com (dashboard, feedback)
- YNAB (app, api, ablink.email, go)
- Monzo (join)
- eToro (api, click.connect)
- Web.com (au)
- Luno
- Snapnames
- HostGator
- OneTrust

## Notes

- All programs were confirmed `accessStatus: "open"` as of June 2026
- Crypto/fintech targets (Fireblocks, Bitso, BitGo) may have aggressive geoblocking — test reachability before enumerating
- Zendesk ($50K) is the highest-value target and worth deep-diving first
- Use direct scanning first; only add proxy rotation if rate-limited