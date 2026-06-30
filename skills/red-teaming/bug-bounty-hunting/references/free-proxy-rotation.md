# Free Proxy Rotation Pool

Build a living proxy pool from free GitHub sources — no paid services, no API keys.

## Architecture

**Location:** `~/proxy-rotator/`
- `proxy_pool.py` — fetches, validates, caches, and exports proxies
- `pool.json` — cached validated proxies with metadata
- `proxies.txt` — plaintext `ip:port` list for curl/tools

## Sources (15 GitHub repos, no API keys)

| Source | Types | Typical Volume |
|--------|-------|---------------|
| TheSpeedX/PROXY-List | HTTP, SOCKS4, SOCKS5 | ~17K total |
| monosans/proxy-list | HTTP, SOCKS4, SOCKS5 | ~1.4K |
| jetkai/proxy-list | HTTP, HTTPS, SOCKS4, SOCKS5 | ~4K |
| roosterkid/openproxylist | HTTPS, SOCKS4, SOCKS5 | ~300 |
| hookzof/socks5_list | SOCKS5 | ~500 |
| proxyscrape.com API | HTTP | Variable |

## Usage

```bash
# Fetch + validate 100 proxies (takes ~60s)
python3 proxy_pool.py --refresh --test 100

# Get a random proxy
python3 proxy_pool.py --get

# Export to plaintext for curl
python3 proxy_pool.py --export
```

## Performance

- **Fetch:** ~12,000 unique IPs in 15 sources, ~30s
- **Validation:** 5s timeout to httpbin.org/ip, 30 concurrent workers
- **Hit rate:** ~15-30% alive (free proxies are ephemeral)
- **Pool size:** ~150-200 validated proxies after 500-test batch

## Integration

```bash
# Use with curl
PROXY=$(python3 proxy_pool.py --get | python3 -c "import sys,json; print(json.load(sys.stdin)['addr'])")
curl -s --proxy "http://$PROXY" --max-time 10 "https://target.com"
```

## Pitfalls

- Free proxies die within hours — refresh the pool every session
- 3-5s timeout is the sweet spot; lower = fewer alive, higher = slower
- HTTP proxies are most common; SOCKS5 throughput is lower
- Don't use proxies for CF-protected sites — CF detects proxy IPs more aggressively
- **Proxy rotation with nuclei is SLOW on Pi.** A single dead proxy causes a 120-second timeout per target. For 18 targets with even one dead proxy, the scan can hang for minutes. **Direct scanning without proxy is faster and just as effective** for most Bugcrowd targets (residential IPs work fine). Only use proxy rotation when you're actively being rate-limited or IP-banned by a specific target.
- **Sequential shell loop beats multi-threaded rotator scripts on Pi.** The `nuclei_rotator.py` script exists but adds overhead (thread management, per-target proxy selection). A simple `for target in $(cat targets.txt); do nuclei -u "$target" ...; done` loop is more reliable.
- **Real-world calibration (June 2026):** 181 proxies in pool, but using them for nuclei scanning caused hangs on multiple targets (dead proxies blocking the sequential loop). Direct scanning completed all 18 targets successfully in ~2.5 minutes (142 templates) or ~13 minutes (977 templates).