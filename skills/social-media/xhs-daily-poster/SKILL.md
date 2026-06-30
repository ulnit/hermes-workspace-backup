---
name: xhs-daily-poster
description: Generate and post daily AI tools content to Xiaohongshu (小红书). Auto-creates cover images and posts at optimal times.
triggers:
  - Daily cron job for Xiaohongshu posting
  - User asks to post AI tools content to XHS
  - User asks to regenerate or republish XHS images
---

# XHS Daily Poster

Generate and post one AI tools / productivity post to Xiaohongshu per day.

## Posting Schedule

- **Morning**: 8:00 AM CST — 早高峰通勤流量，用户刷手机最多
- **Evening**: 20:00 PM CST — 晚间休闲时段，互动率最高
- **Avoid**: 12:00-14:00 (竞争激烈), 凌晨 (用户少)

Set up via Hermes cron:
```bash
# Morning post
hermes cron create "0 8 * * *" --prompt "..." --skills xhs-daily-poster

# Evening post
hermes cron create "0 20 * * *" --prompt "..." --skills xhs-daily-poster

# Weekly analytics
hermes cron create "0 9 * * 1" --prompt "..." --skills xhs-daily-poster
```

## Verification & Analytics

After posting, check the note ID and score:
```bash
xhs my-notes --json | python3 -c "
import sys, json
data = json.load(sys.stdin)
for note in data.get('data', {}).get('notes', [])[:10]:
    print(f\"{note['note_id']}: {note.get('title','?')} - {note.get('interact_info',{})}\")
"
```

Track engagement growth week-over-week. Target: 100+ likes/post within 2 weeks.

## Market Research First

Before creating content, research what's trending:

```bash
# Search hot topics with engagement data
xhs search "AI工具" --sort popular --json | python3 -c "
import sys, json
data = json.load(sys.stdin)
for item in data['data']['items'][:5]:
    card = item['note_card']
    interact = card['interact_info']
    print(f\"{card['display_title'][:40]}\")
    print(f\"  👍{interact['liked_count']} ⭐{interact['collected_count']} 💬{interact['comment_count']}\")
"
```

**Key metrics from actual research (2026-06):**
- AI工具: 137K avg likes, very high collect rate (users save for later)
- 效率提升: 333K avg likes, highest volume
- AI赚钱: 92K avg likes, lower competition
- 副业: 1.2K avg likes — surprisingly low, avoid

## Content Rotation

Cycle through these topics, never repeating within 3 posts:
1. AI工具推荐 (free tools) — highest save rate
2. AI效率技巧 (productivity tips) — widest audience
3. AI副业方法 (side hustle methods) — low competition
4. AI工具对比 (tool comparisons) — high engagement
5. AI行业动态 (industry news) — freshness factor

Check previous posts before generating: `xhs my-notes --json`

## Post Template

```yaml
Title: 吸引眼球的标题，20字以内
Body: |
  开头hook + 数字分点列举(5点) + 互动引导
  结尾: "收藏起来，用到的时候翻出来看"
  结尾: "关注我，每天分享XXX"
  NO emoji in body — Pi has no emoji font
Tags: #AI工具 #效率提升 #打工人必备 + 2-3个相关标签
Image: 1080x1440 PNG, dark theme, red accent
```

## Image Generation

**CRITICAL: Three rules for zero-□ images on Raspberry Pi.**

### Rule 1: Mixed Fonts
Use TWO fonts, not one. Switch character-by-character:

| Character type | Font | Path |
|---------------|------|------|
| CJK (Chinese) | DroidSansFallbackFull | `/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf` |
| Latin / numbers / symbols | DejaVuSans | `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` |

```python
def is_cjk(ch):
    cp = ord(ch)
    return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
            0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF or
            0x2F800 <= cp <= 0x2FA1F or 0x3000 <= cp <= 0x303F or
            0xFF00 <= cp <= 0xFFEF or 0xFE30 <= cp <= 0xFE4F)
```

For each character: if CJK → DroidSansFallbackFull, else → DejaVuSans.

### Rule 2: Emoji via Symbola (install once)
The Pi has no emoji font by default. Install Symbola font (no sudo needed):

```bash
apt-get download fonts-symbola
dpkg-deb -x fonts-symbola_*.deb /tmp/symbola-extract
cp /tmp/symbola-extract/usr/share/fonts/truetype/ancient-scripts/Symbola_hint.ttf ~/.fonts/Symbola.ttf
fc-cache -f ~/.fonts/
```

Symbola provides black-and-white emoji glyphs that render correctly in PIL and are readable by the vision model. Add it as the third font:

| Character type | Font | Path |
|---------------|------|------|
| Emoji (U+1F300-U+1F9FF, etc.) | Symbola | `~/.fonts/Symbola.ttf` |
| CJK (Chinese) | DroidSansFallbackFull | `/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf` |
| Latin / numbers / symbols | DejaVuSans | `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` |

### Rule 3: NO Brackets as Icons
`[写]` `[选]` `[文]` — the brackets `[]` are read as □ by the vision model. Use emoji via Symbola instead.

### Proven Templates

**Primary: `scripts/image-gen-pro.py`** — multi-theme generator with 8 distinct color palettes. USE THIS for all new posts. Each post gets a unique visual identity.

```python
from image_gen_pro import create_cover
create_cover(
    title_lines=['Line 1', 'Line 2'],
    items=[('🤖', 'Title', 'Description'), ...],  # 5 items
    subtitle='Subtitle in accent color',
    tagline='Bottom tagline',
    output_path='~/xhs_post.png',
    theme_name=None,  # None = random, or 'cyber'/'sunset'/'forest'/etc.
)
```

**8 Themes:**
| Theme | Name | Vibe |
|-------|------|------|
| midnight | 极夜蓝 | Hot red accent, classic night |
| cyber | 赛博紫 | Neon green, grid lines |
| sunset | 落日橙 | Warm orange, floating circles |
| forest | 森林绿 | Fresh green, leaf curves |
| ocean | 深海青 | Cyan, wave patterns |
| rose | 玫瑰金 | Pink, scattered dots |
| amber | 琥珀金 | Gold, diamond shapes |
| lavender | 薰衣草 | Purple, star crosses |

**Fallback: `scripts/image-gen-mixed.py`** — simpler single-theme version. Use only if pro script has issues.

Key design elements (both scripts):
- 1080×1440 PNG, card-based layout with glass-morphism
- Numbered badges, emoji icons, subtitle, divider, CTA footer
- Three-font rendering (Symbola emoji + DejaVuSans Latin + DroidSansFallbackFull CJK)
- Install: `pip install Pillow` (should already be available)

## Posting

```bash
xhs post \
  --title "TITLE" \
  --body "BODY" \
  --images /home/sean/xhs_post.png \
  --topic "AI工具" \
  --json
```

Success response: `{"ok": true, "data": {"id": "NOTE_ID", "score": N}}`

## Knowledge-Powered Content Pipeline

**NEW**: Each post is now generated from a knowledge brain that continuously collects AI news from HackerNews, Reddit, and arXiv. The pipeline:

1. **📡 Collect** — `web-scraper.py` fetches latest AI stories every 6 hours
2. **🧠 Store** — `knowledge-brain.py` persists to SQLite with FTS5 full-text search
3. **🔍 Search** — Content creator queries knowledge base for inspiration
4. **✍️ Create** — Unique angles generated from real trends (8 angles per topic)
5. **🎨 Design** — Random theme from 8 palettes for visual variety
6. **📤 Post** — Auto-publish to Xiaohongshu

### Pipeline Script

```bash
# Manual run
python3 ~/.hermes/scripts/content-pipeline.py
```

This script (`content-pipeline.py`) orchestrates the full flow:
- Collects fresh knowledge
- Searches for relevant insights
- Generates unique content angle
- Creates themed cover image
- Posts to Xiaohongshu

### Content Angles (8 per topic)

The knowledge-powered creator generates these angles:
1. **Contrarian take** — "为什么X不是你想的那样"
2. **Step-by-step tutorial** — "从零开始的完整指南"
3. **Comparison** — "2026年X工具横评"
4. **Personal story** — "我用X省下的100小时"
5. **Industry insight** — "X正在改变这3个行业"
6. **Tool roundup** — "收藏！X必备的7个免费工具"
7. **Mistakes to avoid** — "新手最常犯的5个错误"
8. **Future prediction** — "2027年X会发展成什么样"

## Republishing / Replacing Posts

XHS does NOT allow replacing images on published posts. To refresh content:

1. **Do NOT rely on `xhs delete`** — the command is experimental and the public web API is unstable. Most delete attempts fail with `api_error`.
2. **Strategy**: Generate new images, post new versions with refreshed content. Old posts with low engagement (0-2 likes) get buried naturally by the algorithm.
3. **Spacing**: When republishing multiple posts, respect the 2/day limit. Use cron jobs to schedule the overflow:
   ```bash
   # Schedule reposts for tomorrow morning
   hermes cron create "2026-XX-XXT08:00:00" --prompt "..." --repeat 1
   ```
4. **Image naming**: Use distinct filenames per post (e.g. `xhs_new_1.png` through `xhs_new_4.png`) to avoid confusion.

## Pitfalls

1. **Mixed fonts are MANDATORY**: DroidSansFallbackFull for Chinese, DejaVuSans for Latin/numbers. Using only one font will produce □ — either for Chinese (DejaVuSans) or Latin (DroidSansFallbackFull).
2. **Emoji requires Symbola font**: Pi has no emoji font by default. Install Symbola once (no sudo): `apt-get download fonts-symbola && dpkg-deb -x fonts-symbola_*.deb /tmp/symbola-extract && cp /tmp/symbola-extract/usr/share/fonts/truetype/ancient-scripts/Symbola_hint.ttf ~/.fonts/Symbola.ttf && fc-cache -f ~/.fonts/`. Then use the three-font approach in `scripts/image-gen-mixed.py`.
3. **NO brackets as icons**: `[写]` `[选]` — the vision model reads brackets as □. Use numbered circles alone.
4. **Image size**: 1080x1440 works best. Keep PNG under 110KB.
5. **xhs login**: Must be logged in first. Check with `xhs status`. Login expires periodically — re-run `xhs login` if posting fails.
6. **Pi memory**: Chromium is too heavy for Pi (905MB RAM). Use xhs-cli directly, NOT OpenCLI for posting.
7. **Post frequency**: Max 2/day (8:00 + 20:00). More triggers spam detection. When republishing, schedule overflow via cron.
8. **`xhs read` vs `xhs note`**: The command is `read`, not `note`. Usage: `xhs read NOTE_ID --json`.
9. **Search sort**: Use `--sort popular` for trend research, `--sort latest` for freshness.
10. **`xhs delete` is unreliable**: The `xhs delete -y NOTE_ID` command uses an experimental public web endpoint. It often fails with `api_error`. Do not plan workflows around deleting posts — post new versions instead.
11. **Vision model for image verification**: `qwen-max` via DashScope (set in `auxiliary.vision.model`). `qwen-vl-max` and `qwen-vl-plus` are blocked on this API key — returns `Model.AccessDenied`. `qwen3.7-plus` supports multimodal input but has weak OCR for mixed CJK/Latin text. `qwen-max` is the best available option. The vision model reads DroidSansFallbackFull-rendered Latin text as □, which is why the mixed-font approach is mandatory for image generation.