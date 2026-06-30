# Knowledge-Powered Content Pipeline

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    KNOWLEDGE BRAIN                            │
│              (SQLite + Full-Text Search)                      │
├─────────────────────────────────────────────────────────────┤
│  📡 Web Scraper Agent                                        │
│     ├─ HackerNews (AI stories)                               │
│     ├─ Reddit r/artificial                                   │
│     └─ arXiv (AI papers)                                     │
│                                                              │
│  🧠 Knowledge Base                                           │
│     ├─ Full-text search (FTS5)                             │
│     ├─ Auto-deduplication (hash-based)                     │
│     └─ Access tracking (hot data rises)                    │
│                                                              │
│  ✍️ Content Creator Agent                                    │
│     ├─ 8 unique angles per topic                           │
│     ├─ Knowledge-backed insights                             │
│     └─ Trend-aware topic rotation                          │
│                                                              │
│  🎨 Image Generator                                          │
│     └─ 8 themes, random per post                             │
│                                                              │
│  📤 Auto Poster                                                │
│     └─ Xiaohongshu @ 08:00 & 20:00                           │
└─────────────────────────────────────────────────────────────┘
```

## Content Angles (8 per topic)

1. **Contrarian take** — "为什么X不是你想的那样"
2. **Step-by-step tutorial** — "从零开始的完整指南"
3. **Comparison** — "2026年X工具横评"
4. **Personal story** — "我用X省下的100小时"
5. **Industry insight** — "X正在改变这3个行业"
6. **Tool roundup** — "收藏！X必备的7个免费工具"
7. **Mistakes to avoid** — "新手最常犯的5个错误"
8. **Future prediction** — "2027年X会发展成什么样"

## Image Themes (8 palettes)

| Theme | Name | Accent | Vibe |
|-------|------|--------|------|
| midnight | 极夜蓝 | #e94560 | Hot red, classic night |
| cyber | 赛博紫 | #00ff58 | Neon green, grid lines |
| sunset | 落日橙 | #ff8c42 | Warm orange, circles |
| forest | 森林绿 | #4ade80 | Fresh green, leaves |
| ocean | 深海青 | #22d3ee | Cyan, waves |
| rose | 玫瑰金 | #f472b6 | Pink, dots |
| amber | 琥珀金 | #f59e0b | Gold, diamonds |
| lavender | 薰衣草 | #a78bfa | Purple, stars |

## Cron Schedule

| Time | Agent | Task |
|------|-------|------|
| **每6小时** | Knowledge | 资讯收集 |
| **08:00** | Content | 小红书早帖 |
| **20:00** | Content | 小红书晚帖 |
| **22:00** | Analytics | 数据追踪 |
| **23:00** | CEO | 每日复盘 |

## Scripts

- `web-scraper.py` — Collect AI news from HackerNews/Reddit/arXiv
- `knowledge-brain.py` — SQLite knowledge base with FTS5
- `content-creator.py` — Generate unique content angles
- `content-pipeline.py` — Orchestrate full pipeline
- `image-gen-pro.py` — Multi-theme cover image generator

## Key Design Decisions

1. **Hash-based deduplication**: MD5 hash of content prevents duplicates
2. **FTS5 full-text search**: Fast keyword search across knowledge base
3. **Random theme selection**: Each post gets unique visual identity
4. **Topic rotation**: Prevents content repetition, cycles through 6 topics
5. **Knowledge-backed content**: Real trends inform unique angles
