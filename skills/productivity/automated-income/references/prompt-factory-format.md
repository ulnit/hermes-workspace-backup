# Prompt Factory — JSON Format Reference

Each prompt in the catalog follows this JSON schema. All fields required unless noted.

## ChatGPT Skill ($9.99)

```json
{
    "title": "AI Meeting Notes to Action Items Converter",
    "price": 9.99,
    "tags": ["writing", "productivity", "workflow", "business"],
    "category": "chatgpt-skill",
    "description": "Transform raw meeting transcripts into structured action items, decisions, and follow-ups. This skill parses messy meeting notes and outputs a clean summary with assigned owners, deadlines, and priority levels.",
    "prompt": "You are an expert meeting summarizer. Given a meeting transcript, extract:\n1. Key decisions made\n2. Action items with owners and deadlines\n3. Open questions\n4. Follow-up items\n\nFormat output as:\n## Decisions\n- [decision]\n\n## Action Items\n- [ ] [task] → @[owner] by [date]\n\n## Open Questions\n- [question]"
}
```

## ChatGPT Image Prompt ($3.99)

```json
{
    "title": "Minimalist Tech Workspace Photography",
    "price": 3.99,
    "tags": ["photograph", "technology", "interior"],
    "category": "chatgpt-image",
    "description": "Generate stunning minimalist desk setups with warm lighting and clean aesthetics. Perfect for tech blogs, portfolio sites, and social media headers.",
    "prompt": "Professional photograph of a minimalist tech workspace, ultra-wide monitor with code editor open, mechanical keyboard with RGB backlight, warm desk lamp, small succulent plant, morning sunlight through window, 4K resolution, shallow depth of field"
}
```

## Free Reputation-Builder ($0)

```json
{
    "title": "Daily Journal Prompt Generator",
    "price": 0,
    "tags": ["writing", "productivity"],
    "category": "chatgpt-text",
    "description": "Generate thoughtful daily journal prompts for self-reflection. Different prompt each day.",
    "prompt": "Generate a unique daily journal prompt for self-reflection. Vary between: gratitude, goal-setting, emotional check-in, creative thinking, problem-solving. Keep it under 30 words."
}
```

## Field Guidelines

| Field | Rules |
|-------|-------|
| `title` | SEO-optimized, 5-10 words, include key differentiator |
| `price` | $9.99 for skills, $3.99 for images, $0 for free tier |
| `tags` | Max 6. Use trending tags from PromptBase front page. No commas, lowercase. |
| `category` | Must match PromptBase categories: `chatgpt-skill`, `chatgpt-image`, `chatgpt-text`, `midjourney`, `gemini-image` |
| `description` | 2-3 sentences. Include use case, target audience, and value proposition. |
| `prompt` | The actual system prompt or image generation prompt. For skills: define role + output format + rules. For images: descriptive style + aesthetic + resolution. |

## Tag Strategy (from PromptBase marketplace analysis)

**High-demand tags for skills**: `writing`, `productivity`, `workflow`, `marketing`, `business`
**High-demand tags for images**: `photograph`, `illustration`, `fantasy`, `technology`, `design`, `graphics`
**Avoid**: overly generic tags without adjectives combined with the base tag (e.g., use `fantasy_illustration` not just `fantasy`)

## Catalog Files

- `skills.json` — Array of skill prompts ($9.99 each)
- `images.json` — Array of image prompts ($3.99 each)
- `free.json` — Array of free prompts ($0, reputation builders)

## Revenue Tracking

Each prompt object can optionally include a `sales` field (integer) for tracking. Update weekly from PromptBase seller dashboard. Target: 25 skill sales/month = $200, or 63 image sales/month = $200.