# Product Build-and-Deploy Pipeline

The repeatable workflow used to go from idea → live product in one session. Every product built this session followed this exact sequence.

## Pipeline Steps

```
1. RESEARCH (15-30 min)
   ├── Scan SV trends (36kr, Bing, HN Algolia) for validated business models
   ├── Check platform accessibility matrix
   └── Select 3-5 most automatable patterns

2. BUILD (10-20 min per product)
   ├── Generate product code (Python stdlib, zero deps)
   ├── Save to ~/products/<product-name>/src/
   ├── Create README.md with PayPal.me pricing + CTA buttons
   └── Test the core functionality (run the script)

3. PUBLISH (5 min per product)
   ├── git init → add → commit
   ├── Create GitHub repo via API: POST /user/repos
   ├── git remote add origin → push -u origin master
   └── Update agent-store index.html

4. MONETIZE (5 min)
   ├── Add product card to agent-store (dark theme, PayPal.me CTA)
   ├── Bump stat counters (products +1, cron jobs +1)
   └── Schedule cron job for ongoing automation

5. CRON INTEGRATION
   ├── Use cronjob tool: action='create', schedule='0 X * * *', deliver='origin'
   ├── enabled_toolsets: ['terminal', 'web', 'file'] (minimum needed)
   └── Prompt must be self-contained (no references to session state)
```

## GitHub Token & Push Pattern

```bash
# Extract token (works reliably in terminal())
TOKEN=*** -d: -f3 /home/sean/.git-credentials | cut -d@ -f1)

# Create repo
curl -s -u "ulnit:${TOKEN}" -X POST https://api.github.com/user/repos \
  -d '{"name":"REPO_NAME","description":"DESC","private":false,"auto_init":false}'

# Push
cd ~/products/REPO_NAME
git remote add origin "https://ulnit:${TOKEN}@github.com/ulnit/REPO_NAME.git"
git push -u origin master
```

**Pitfall**: Do NOT nest `$()` inside `$()` in terminal() — shell eval mangles nested subshells. Extract token to a variable first, then use `${TOKEN}`.

## Per-Product File Structure

### API Gateway (reselling/proxying AI APIs)
```
gateway-name/
├── README.md           # Pricing tiers, quick start, supported models
├── src/gateway.py      # http.server HTTP proxy (stdlib only, zero deps)
├── src/manage_keys.py  # API key CRUD (create/list/revoke)
└── usage.json          # Auto-generated usage tracking
```

### Chrome Extension (browser-based AI tools)
```
extension-name/
├── README.md           # Sales pitch, install guide
├── src/
│   ├── manifest.json   # Manifest V3
│   ├── popup.html      # 320px dark-themed popup
│   ├── popup.js        # Mode selection, message bridge
│   ├── content.js      # DOM injection, text processing
│   ├── styles.css      # Injected toolbar/result styles
│   └── icons/          # 16/48/128px PNGs
```

### Affiliate Network (multi-niche blog generator)
```
affiliate-network/
├── README.md           # Network overview, monetization strategy
├── generate_posts.py   # Multi-niche post generator with affiliate links
└── niches/             # Generated posts (YYYY-MM-DD-niche.md)
```

### Video Factory (automated video content)
```
video-factory/
├── README.md           # Sales pitch, monetization potential
├── src/generator.py    # Full pipeline: script gen → slides → SRT → ffmpeg
├── output/             # Generated videos (per-topic subdirectories)
│   └── topic_TIMESTAMP/
│       ├── slide_*.png # Individual slide images (1080p)
│       ├── subtitles.srt # Caption file
│       └── *.mp4       # Final video (1080p, H.264, ~450KB/46s)
└── assets/             # (future) background music, logos
```

### GitHub Pages product (data/content subscription)
```
product-name/
├── README.md           # Sales pitch + PayPal.me CTA
├── index.html          # Dark-themed landing page
├── scraper.py          # Data collection (stdlib only)
├── data/               # Collected data
└── .gitignore
```

### GitHub Pages blog (SEO affiliate)
```
blog-name/
├── README.md           # With product links
├── index.md            # Jekyll home page
├── _config.yml         # theme: minima
├── _posts/             # YYYY-MM-DD-slug.md
└── .gitignore
```

## Agent-Store Update Pattern

The agent-store (`ulnit/agent-store`) is a single `index.html` with product cards organized by tier. When adding a new product:

1. Edit `index.html` directly with `patch` tool (no clone/pull needed — store is already in `~/products/store/`)
2. Add a new `<div class="card">` block in the appropriate tier section
3. Bump the stat counter at the top (`<div class="stat-num">N</div>`)
4. Commit and push — GitHub Pages auto-deploys

Card template:
```html
<div class="card">
<span class="badge badge-new">NEW</span>
<h2>🎯 Product Name</h2>
<p>Short description (2 lines max)</p>
<p class="price">$XX<small>unit</small></p>
<a href="https://paypal.me/ulnit/XX" class="btn btn-buy">Buy → $XX</a>
<a href="https://github.com/ulnit/repo-name" class="btn btn-gh">GitHub →</a>
</div>
```

## Current Cron Schedule (all active)

| Time | Product | Frequency |
|------|---------|-----------|
| every 5m | Gateway Watchdog | background |
| every 10m | AI API Gateway Health Check | background |
| 6:00 daily | Affiliate Blog Generator | 3 niches × 1 post |
| 7:00 daily | AI Video Generator | 1 video |
| 8:00 daily | Daily Bugcrowd Scan | recon |
| 9:00 daily | Dev.to Daily Article | 1 article |
| Mon 8:00 | AI Tools Radar Weekly | report |
| Mon 9:00 | Weekly Revenue Report | all products |
| Tue 8:00 | AI Agent Weekly Newsletter | issue |
| Wed 10:00 | SEO Blog Weekly | 1 post |
| Fri 14:00 | Prompt Factory Weekly | 3 prompts |
| Sat 11:00 | Ebook Bonus Chapter | 1 chapter |