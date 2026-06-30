# Network Access Patterns from Raspberry Pi

## What Works (eth0 Direct, No VPN)

| Source | Access | Method | Best For |
|--------|--------|--------|----------|
| **Bing** (cn.bing.com) | ✅ | `curl --interface eth0` | Primary search engine |
| **36kr** (36kr.com) | ✅ | Browser snapshot | Chinese AI/startup trends |
| **机器之心** (jiqizhixin.com) | ✅ | Browser snapshot | Chinese AI news |
| **少数派** (sspai.com) | ✅ | Browser snapshot | Chinese tech/product reviews |
| **GitHub** (github.com) | ✅ | git + REST API | Code, repos, Pages |
| **Dev.to** (dev.to) | ✅ | Forem REST API | Developer content publishing |
| **HN Algolia** (hn.algolia.com) | ✅ | REST API | Startup/YC signals |
| **IndieHackers** (indiehackers.com) | ✅ | curl (SSR content only) | Indie maker revenue stories |
| **httpbin** (httpbin.org) | ✅ | curl | Network testing |
| **Bugcrowd** (bugcrowd.com) | ✅ | Cookie auth | Bug bounty |

## What's Blocked (GFW — No Access Even With eth0)

| Source | Reason |
|--------|--------|
| **Google** (google.com) | GFW blocked |
| **DuckDuckGo** | GFW blocked |
| **Reddit** | GFW blocked |
| **Hacker News** (news.ycombinator.com) | GFW blocked |
| **Medium** | GFW blocked |

## VPN Limitations

- **VPN IPs blocked by Cloudflare**: Most major sites use Cloudflare CDN which blocks VPN IP ranges
- **VPN works for**: httpbin.org, some non-CF sites
- **VPN does NOT work for**: Google, DuckDuckGo, Reddit, HN, Wikipedia (all behind CF on VPN IPs)
- **Routing**: `0.0.0.0/1` and `128.0.0.0/1` via tun0, with specific routes (like httpbin) via eth0

## Bing Search Extraction Patterns

### Curl (Recommended — Most Reliable)

```bash
# Basic search
curl -sL --interface eth0 --connect-timeout 10 \
  'https://www.bing.com/search?q=YOUR+QUERY' | \
  grep -oP '<h2[^>]*><a[^>]*>([^<]+)</a></h2>'

# RSS format (cleaner titles)
curl -sL --interface eth0 --connect-timeout 10 \
  'https://www.bing.com/search?q=YOUR+QUERY&format=rss' | \
  grep -oP '<title>(?!!\[CDATA\[)([^<]+)</title>'

# News search
curl -sL --interface eth0 --connect-timeout 10 \
  'https://www.bing.com/news/search?q=YOUR+QUERY&FORM=HDRSC7'
```

### Browser (NOT Recommended for Bing)

Bing browser snapshots are very sparse (~25 elements) — bot detection strips search results. Use curl instead.

### Browser (Recommended for Chinese Sites)

36kr, 机器之心, 少数派 browser snapshots are rich (100-188 elements). Use `browser_navigate` + `browser_snapshot` for these.

## 36kr Search Tips

- **Best query**: `AI赚钱` (most results, 7+ articles)
- **Avoid**: overly specific queries like `AI被动收入自动化` (no results)
- **Article dates**: Look for recent articles (2026-05-22 was the newest found)
- **Key signals**: "大厂裸辞靠AI赚钱年入近百万", "API收入两倍于OpenAI", "28天写4万行代码"

## GitHub Token Extraction

When GitHub API calls fail in `terminal()` due to `$()` nesting issues:

```bash
# Extract token to file (reliable)
cut -d: -f3 /home/sean/.git-credentials | cut -d@ -f1 > /tmp/ghtoken
# Use in subsequent commands
TK=$(cat /tmp/ghtoken)
curl -s -u "ulnit:$TK" https://api.github.com/...
```