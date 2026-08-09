# Dashscope Image Generation — API Status & Workarounds

> Updated: 2026-07-29
> Status: API returns `InvalidParameter` / "url error" for all tested formats

## The Problem

Dashscope image generation models (`wan2.7-image-pro`, `qwen-image-2.0-pro`) are listed in the model catalog but the API endpoint returns a persistent `InvalidParameter` error regardless of request format:

```json
{"code":"InvalidParameter","message":"url error, please check url！"}
```

**Tested and FAILED formats:**
- `POST /api/v1/services/aigc/text2image/image-synthesis` with `"model": "wan2.7-image-pro"`
- `POST /api/v1/services/aigc/text2image/image-synthesis` with `"model": "qwen-image-2.0-pro"`
- OpenAI-compatible `POST /v1/images/generations` → 404
- Chat completions with image generation → 400/403

**Verified working:** Text models (qwen3.7-plus, deepseek-v4-pro, glm-5.2) work fine with the same API key.

## Root Cause

Unknown. Possible causes:
1. The image generation endpoint URL has changed and is not documented
2. The account lacks image generation quota (though models appear in the catalog)
3. The service requires a different base URL or regional endpoint

## Verified API Key

```
见 ~/.hermes/dashscope_api_key.txt（勿写入仓库）
```

This key works for text models but fails for image generation.

## Workarounds

### Option 1: Pollinations.ai (Free, No API Key Required)

**Status**: Working but returns inconsistent sizes (665x886 instead of 1080x1440)

```bash
curl -s "https://image.pollinations.ai/prompt/Dark%20futuristic%20tech%20background?width=1080&height=1440&seed=42&nologo=true" -o /tmp/bg.png
```

**Issues:**
- Returns 665x886 instead of requested 1080x1440
- Requires post-processing (resize with PIL)
- Quality varies

### Option 2: Pollinations.ai with API Key

**Status**: Untested with the provided key `sk_gxbvyKVryiqZt8pZJS17ovufdfscNWp1`

```python
import urllib.parse
import requests

api_key = "sk_gxbvyKVryiqZt8pZJS17ovufdfscNWp1"
prompt = "Dark futuristic tech background with glowing neon lines"
encoded = urllib.parse.quote(prompt)
url = f"https://image.pollinations.ai/prompt/{encoded}?width=1080&height=1440&seed=42&nologo=true&api_key={api_key}"

response = requests.get(url, timeout=120)
with open('/tmp/bg.png', 'wb') as f:
    f.write(response.content)
```

### Option 3: Local SVG/PIL (Current Default)

Use `image-gen-svg.py` which generates unique SVG backgrounds with cairosvg. Zero cost, reliable, but less "creative" than AI-generated images.

### Option 4: LLM CSS Background

Use `xhs_ai_css_bg_publisher.py` which generates CSS backgrounds via LLM and renders with Chromium. See `references/llm-css-background-generation.md`.

## Recommended Approach

For now, **use local SVG/PIL generation** (`image-gen-svg.py`) as the primary method. When Dashscope image generation becomes available:

1. Update `xhs_ai_bg_publisher.py` to use the correct API format
2. Test with a simple prompt first
3. Integrate into the publishing pipeline

## To Re-enable AI Image Generation

1. Check Alibaba Cloud Console → Model Studio → Image Generation for quota status
2. Verify the correct API endpoint from official documentation
3. Test with a minimal prompt first
4. Update `scripts/xhs_ai_bg_publisher.py` with the working format
