# Comprehensive Automated Money-Making Methods (2025-2026)

Full research report covering 10 categories and 130+ platforms, with automation ratings, earning potential, and setup complexity. Original file: ~/automated_money_methods_zh.md

## Quick Reference: Best Methods for Raspberry Pi

### Tier 1 — Pure Passive, Zero Ongoing Work
| Method | Monthly | Setup |
|--------|---------|-------|
| Honeygain (bandwidth sharing) | $10-50 | Docker needed |
| EarnApp (bandwidth sharing) | $10-50 | Docker needed |
| PacketStream (proxy traffic) | $5-30 | Docker/native |
| Grass Network (bandwidth mining) | $5-50 | Browser ext |
| Pawns.app (internet sharing) | $5-30 | Docker |

### Tier 2 — Build Once, Earn Forever
| Method | Monthly | Platform |
|--------|---------|----------|
| GitHub digital products + PayPal | $50-500 | github.com + paypal.me |
| PyPI packages with sponsor links | $20-200 | pypi.org |
| Gumroad scripts/tools | $50-10000 | gumroad.com |
| PromptBase AI prompts | $20-500 | promptbase.com |
| CodeCanyon code plugins | $50-500 | codecanyon.net |
| Chrome Web Store extensions | $50-3000 | chrome.google.com |

### Tier 3 — Content Engine (AI-Generated)
| Method | Monthly | Platform |
|--------|---------|----------|
| Medium Partner Program | $10-1000 | medium.com |
| NewsBreak Creator | $10-300 | newsbreak.com |
| Amazon KDP low-content books | $100-10000 | kdp.amazon.com |
| YouTube Shorts AI videos | $50-5000 | youtube.com |
| Spotify AI podcasts | $20-2000 | anchor.fm / spotify |
| Dev.to + sponsors | $10-500 | dev.to |
| Substack newsletter | $100-10000 | substack.com |

### Tier 4 — Service Automation
| Method | Monthly | Platform |
|--------|---------|----------|
| Fiverr AI gigs (auto-delivery) | $50-5000 | fiverr.com |
| Upwork AI proposals | $500-10000 | upwork.com |
| Contra zero-commission | varies | contra.com |

### Tier 5 — Trading (Requires Capital)
| Method | Monthly | Platform |
|--------|---------|----------|
| Pionex grid trading bots | $50-500 | pionex.com |
| Hummingbot market making | varies | hummingbot.org |
| Freqtrade (Python) | varies | freqtrade.io |
| dYdX perpetuals | varies | dydx.exchange |
| Uniswap V3 LP | 10-50% APY | uniswap.org |

### Tier 6 — Data/Services
| Method | Monthly | Platform |
|--------|---------|----------|
| Apify Store scrapers | $50-5000 | apify.com |
| RapidAPI Hub | $50-5000 | rapidapi.com |
| DePIN mining (Helium, etc.) | $10-500 | varies |
| Microsoft Rewards (auto-search) | $5-20 | account.microsoft.com |
| Swagbucks (auto tasks) | $30-150 | swagbucks.com |

## Platform Registration Notes

### Platforms Blocked by MITM Proxy (Needs User's Clean Browser)
- Fiverr (PerimeterX PXCR10002539)
- Medium (ERR_CERT_COMMON_NAME_INVALID)
- Gumroad (timeout)
- Most sites with Cloudflare JS Challenge

### Platforms Accessible via API/Curl
- GitHub (git credential helper)
- PyPI (upload.pypi.org)
- HackerOne (read-only API)
- Bugcrowd (cookie auth)

### PyPI Upload — POST Only
PyPI no longer supports username/password auth (May 2026). Two options:
1. API Token: Generate at https://pypi.org/manage/account/token/ → use `__token__` as username
2. Trusted Publishers: OIDC via GitHub Actions — no token needed