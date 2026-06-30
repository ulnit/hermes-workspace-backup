---
name: autoincome-lab
description: Multi-agent automated profit organization. Orchestrates content creation, traffic generation, product sales, and analytics via autonomous agents.
triggers:
  - User asks to automate income generation
  - User wants a multi-agent system for content/affiliate/product monetization
  - Setting up automated social media posting with analytics
  - Creating a knowledge-powered content pipeline
---

# AutoIncome Lab — Multi-Agent Profit Organization

A fully automated system that runs 24/7 to generate income through content creation, traffic building, and product sales.

## Architecture

```
                    ┌─────────────────┐
                    │   CEO Agent     │  ← Daily review @ 23:00
                    └────────┬────────┘
        ┌────────────────────┼────────────────────┐
        │                    │                    │
   ┌────▼────┐         ┌────▼────┐         ┌────▼────┐
   │ Content │         │ Product │         │ Traffic │
   │  Agent  │         │  Agent  │         │  Agent  │
   │(小红书) │         │(LemonS) │         │(Dev.to) │
   └────┬────┘         └────┬────┘         └────┬────┘
        │                    │                    │
   ┌────▼────┐         ┌────▼────┐         ┌────▼────┐
   │ Image   │         │Analytics│        │ Trend   │
   │ Agent   │         │ Agent   │        │Research │
   └─────────┘         └─────────┘        └─────────┘
```

## Agents

### 1. Content Agent (小红书)
- **Schedule**: 08:00 & 20:00 daily
- **Script**: `content-pipeline.py`
- **Features**:
  - Knowledge-powered content (HackerNews + Reddit + arXiv)
  - 8 unique visual themes (random per post)
  - 8 content angles per topic
  - Auto-image generation with card-based layout

### 2. Product Agent (LemonSqueezy)
- **Schedule**: Sundays @ 09:00
- **Script**: `income-tracker.py`
- **Features**:
  - Sales tracking via API
  - Weekly revenue reports
  - Product performance analytics

### 3. Traffic Agent (Dev.to + SEO)
- **Schedule**: Daily @ 09:00 (Dev.to), Wednesdays @ 10:00 (SEO blog)
- **Features**:
  - Auto-publish to Dev.to
  - SEO-optimized blog posts
  - GitHub Pages deployment

### 4. Analytics Agent
- **Schedule**: Daily @ 22:00
- **Script**: `analytics-agent.py`
- **Features**:
  - XHS metrics collection (likes, collects, views)
  - SQLite persistent storage
  - Week-over-week trend analysis

### 5. CEO Agent
- **Schedule**: Daily @ 23:00
- **Script**: `ceo-agent.py`
- **Features**:
  - Cross-channel data aggregation
  - Strategy recommendations
  - Daily report generation

### 6. Knowledge Brain
- **Schedule**: Every 6 hours
- **Script**: `web-scraper.py`
- **Sources**:
  - HackerNews (AI stories)
  - Reddit r/artificial
  - arXiv (AI papers)
- **Storage**: SQLite with FTS5 full-text search
- **Deduplication**: MD5 hash-based

### 7. Trend Research
- **Schedule**: Mondays @ 09:00
- **Script**: `trend-research.py`
- **Features**:
  - XHS hot topic search
  - Engagement analysis
  - Content suggestions

## Cron Schedule

| Time | Agent | Task |
|------|-------|------|
| **08:00** | Content | 小红书早帖 |
| **09:00** | Traffic | Dev.to 推广 |
| **09:00** | Product | 收入追踪 (周日) |
| **10:00** | Traffic | SEO博客 (周三) |
| **20:00** | Content | 小红书晚帖 |
| **22:00** | Analytics | 数据追踪 |
| **23:00** | CEO | 每日复盘 |
| **每6小时** | Knowledge | 资讯收集 |
| **周一09:00** | Research | 趋势研究 |

## Scripts

All scripts live in `~/.hermes/scripts/`:

- `content-pipeline.py` — Full pipeline: collect → think → create → post
- `web-scraper.py` — Collect AI news from web
- `knowledge-brain.py` — SQLite knowledge base with FTS5
- `analytics-agent.py` — Metrics tracking
- `ceo-agent.py` — Daily review report
- `income-tracker.py` — LemonSqueezy sales tracking
- `trend-research.py` — XHS trend analysis

## Revenue Model

```
小红书流量 → 个人主页 → LemonSqueezy产品
     ↓
Dev.to文章 → GitHub Stars → 品牌效应
```

**Products**:
- AI Agent Toolkit ($9)
- Bug Bounty Automation Kit ($15)

**Income Targets**:
| 阶段 | 时间 | 月收入 |
|------|------|--------|
| 启动期 | 1-2月 | $0-50 |
| 成长期 | 3-6月 | $50-300 |
| 稳定期 | 6-12月 | $300-1000 |
| 扩张期 | 12月+ | $1000+ |

## Setup

```bash
# 1. Ensure xhs-cli is logged in
xhs status

# 2. Ensure LemonSqueezy API key exists
# ~/.hermes/lemonsqueezy_api_key.txt

# 3. Deploy all cron jobs
hermes cron create "0 */6 * * *" --script web-scraper.py
hermes cron create "0 8 * * *" --script content-pipeline.py
hermes cron create "0 20 * * *" --script content-pipeline.py
hermes cron create "0 22 * * *" --script analytics-agent.py
hermes cron create "0 23 * * *" --script ceo-agent.py
hermes cron create "0 9 * * 0" --script income-tracker.py
hermes cron create "0 9 * * 1" --script trend-research.py
```

## Monitoring

All agents report via cron delivery. Check status:
```bash
hermes cron list
```

## Pitfalls

1. **xhs-cli login expires**: Re-run `xhs login` if posting fails
2. **Reddit rate limits**: Web scraper may timeout — retry next cycle
3. **Image size**: Keep PNGs under 130KB for reliable upload
4. **Post frequency**: Max 2/day on XHS to avoid spam detection
5. **Knowledge freshness**: 6-hour collection cycle ensures timely content
