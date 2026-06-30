# Silicon Valley Trend Scanning — Search Queries & Signal Patterns

## HN Algolia Search Queries (ranked by signal yield)

```python
# Primary queries — high signal, run every scan:
"AI agent startup YC"              # → Find YC-backed agent companies
"Show HN AI agent"                 # → Maker projects to clone/adapt
"Launch HN"                        # → YC launches (filter by AI/agent in title)
"MRR revenue indie maker"          # → Revenue reports, validated models
"AI wrapper OR vertical SaaS"      # → Domain-specific AI products

# Secondary queries — run when seeking new angles:
"newsletter paid substack revenue" # → Content monetization signals
"chrome extension AI monetization" # → Low-barrier product format
"data monetization dataset API"    # → Data-as-a-Service signals
"agent marketplace sell buy"       # → New platforms to list on
```

## Signal-to-Product Mapping

| HN Signal | Points Threshold | Product Type | Time to Build |
|-----------|-----------------|-------------|---------------|
| "Launch HN: X (YC S24)" | Any | Agent Templates for X's category | 2-4 hours |
| "Show HN: X" + >50 pts | >50 | Clone with AI automation | 4-8 hours |
| "I made $X in Y months" | >30 | Copy model, add AI | 1-3 days |
| "X is now free/permanent" | >100 | Build on top of it | 2-6 hours |
| "Why X failed" | >50 | Build the replacement | 1-5 days |

## Key Sessions (Historical Reference)

### Session 2026-05-30: YC S24 Agent Infrastructure
- **Signal**: Voker (YC S24) — agent analytics; InsForge — Heroku for agents; AISlop — AI code quality
- **518 HN points** across 3 stories
- **Products built**: Vertical AI Agent Templates (5 industries, $15-34), DevTrends API (freemium), AI Agent Weekly (newsletter)
- **Pattern**: Infrastructure companies validated the "agent economy" thesis → built application layer (templates, not infrastructure)

## Anti-Patterns Learned

- **Don't build infrastructure** (agent hosting, monitoring, analytics). These need scale + enterprise sales that a Pi can't support. The money is in the APPLICATION layer.
- **Don't clone YC companies directly**. Build complementary products. Voker builds analytics → we build the agents that need analytics.
- **Free-tier products validate demand**. Before investing in a full pipeline, check if the free version gets downloads/traffic on PromptBase, GitHub, or Dev.to.
- **Bundle beats individual**. Products that solve adjacent problems sell better as a bundle ($79 for 5 templates) than individually ($15-34 each).