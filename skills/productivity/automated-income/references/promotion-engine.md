# Promotion Engine — Automated Marketing Strategy

## 3-Day Rotation Pattern

The Daily Promotion Engine cron job (`0 10 * * *`) rotates through three promotion modes:

### Day 1, 4, 7... (Social Proof & Cross-Promotion)
- Check GitHub stars across ALL product repos via API
- Check Dev.to article reactions/comments for recent posts
- Cross-link top 2 products: add "Featured In" section pointing to each other
- Update agent-store stats if changed

### Day 2, 5, 8... (Content Marketing — Dev.to)
- Publish ONE promotion-focused article to Dev.to via Forem API
- Topic rotation: product deep-dives → success stories → tutorials → comparisons
- Tags: max 4, choose from [ai, automation, raspberrypi, tutorial, saas, video, api, productivity]
- CTA: clear link to agent-store + specific product page
- **Rate limit**: Dev.to allows ~2 articles/minute. Wait 35s between publishes. If 429, wait 60s and retry.

### Day 3, 6, 9... (SEO & Discovery)
- Use Bing search (curl --interface eth0) to check product keyword rankings
- Key searches to monitor:
  - "AI API reselling" → ai-api-gateway
  - "AI video automation" → ai-video-factory
  - "AI agent templates" → agent-templates
  - "Raspberry Pi AI products" → all products
- If products missing from results, update README with better SEO keywords
- Update most under-performing product README with targeted keywords

## Dev.to Article Series Template

Each product gets a promotion article. Structure:

```markdown
## [Hook — surprising stat or personal story]

[1 paragraph context]

## [How It Works — technical overview]

[3-4 steps with code/architecture]

## [The Numbers — monetization/revenue]

[Table with revenue projections]

## [Why This Matters — market validation]

[Data point from 36kr, HN, or industry report]

## [Get Started — CTA]

👉 [GitHub link]
👉 [Agent Store link]

[Code block for quick start]
```

## Cross-Linking Strategy

1. **GitHub Profile** (ulnit/ulnit README.md) — Featured products section with 4 top picks
2. **Product READMEs** — "Related Products" section linking to 2-3 related products
3. **Agent Store** — Product cards with GitHub links, Dev.to links where applicable
4. **Dev.to articles** — Link to agent-store at end of every article

## Bing SEO Monitoring Queries

```bash
# Check if our products appear in Bing for key searches
for query in "AI API reselling" "AI video automation" "AI agent templates" "Raspberry Pi AI products"; do
  curl -sL --interface eth0 --connect-timeout 10 \
    "https://www.bing.com/search?q=$(echo $query | sed 's/ /+/g')" | \
    grep -c "ulnit"
done
```

## Success Metrics

| Metric | Target | Tool |
|--------|--------|------|
| GitHub stars | 1+ per product | GitHub API |
| Dev.to reactions | 5+ per article | Dev.to API |
| Dev.to comments | 2+ per article | Dev.to API |
| Bing search presence | Product name appears in top 10 | curl + grep |
| Agent-store traffic | GitHub Pages analytics | GitHub API |