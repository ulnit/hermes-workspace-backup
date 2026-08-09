"""
XHS Cover Image Generator — AI Background (wan2.7-image-pro) + PIL Overlay + VL Review

流程:
  1. 根据话题生成 AI 背景图 (1080x1440, wan2.7-image-pro)
  2. PIL 叠加文字内容（复用 image-gen-svg 的排版逻辑）
  3. qwen3-vl-flash 审图（检查畸形/乱码）
  4. 审图不通过或生成失败 → 自动回退 SVG 方案

Usage:
    python3 image-gen-ai.py --title "标题" --topic "AI编程" --output /tmp/cover.png
    from image_gen_ai import create_cover_ai
"""

import os
import sys
import json
import time
import random
import subprocess
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

# ── Configuration ─────────────────────────────────────────
def _load_api_key():
    """Load API key from env or file (never hardcode)."""
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    if not key:
        key_path = os.path.expanduser("~/.hermes/dashscope_api_key.txt")
        try:
            with open(key_path) as f:
                key = f.read().strip()
        except FileNotFoundError:
            pass
    return key


API_KEY = _load_api_key()
GEN_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
VL_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
GEN_MODEL = "wan2.7-image-pro"
VL_MODEL = "qwen3-vl-flash"
WIDTH, HEIGHT = 1080, 1440
SIZE_STR = "1080*1440"  # 用 * 不是 x！

# 话题 → 背景风格映射
TOPIC_BG_STYLES = {
    "ai_coding": "深色科技感编程界面背景，代码流光效果，蓝紫色调，中央留白区域",
    "ai_video": "电影级光影背景，胶片光晕效果，暖色调，画面简洁留白",
    "ai_design": "设计师工作台俯视图，柔和渐变背景，粉紫色调，极简风格",
    "ai_research": "知识图谱可视化背景，节点连线发光，深蓝绿色调，中央留白",
    "ai_automation": "自动化流水线齿轮机械背景，金属质感，蓝灰色调，简洁",
    "ai_agent": "未来机器人助手剪影，霓虹光效，暗色背景，赛博朋克风",
    "ai_service": "自由职业者工作场景，温暖光线，咖啡色调，简约插画风",
    "ai_money": "金色光效抽象背景，钱币元素虚化，暗金色调，高级感",
    "ai_side_hustle": "城市夜景窗边工作场景，暖黄灯光，励志氛围，简洁",
}
DEFAULT_BG_STYLE = "极简主义深色渐变背景，柔和光效，高级感，中央大面积留白"


def generate_ai_background(prompt: str, output_path: str, retries: int = 2) -> str:
    """调用 wan2.7-image-pro 生成背景图，返回本地路径。失败返回 None。"""
    full_prompt = f"{prompt}。高质量，细节丰富，光影自然，4K画质，无文字，无水印"

    payload = json.dumps({
        "model": GEN_MODEL,
        "input": {"messages": [{"role": "user", "content": [{"text": full_prompt}]}]},
        "parameters": {"size": SIZE_STR}
    }).encode('utf-8')

    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                GEN_URL,
                data=payload,
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                }
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode('utf-8'))

            # 提取图片 URL
            url = data['output']['choices'][0]['message']['content'][0]['image']

            # 立即下载（OSS URL 24h 过期）
            urllib.request.urlretrieve(url, output_path)

            if os.path.exists(output_path) and os.path.getsize(output_path) > 50000:
                print(f"✓ AI background generated: {output_path} ({os.path.getsize(output_path)//1024}KB)")
                return output_path
            else:
                print(f"⚠ Generated file too small, retrying...")

        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', errors='ignore')[:200]
            print(f"⚠ HTTP {e.code}: {body}")
            if e.code == 429:
                wait = 15 * (attempt + 1)
                print(f"  Rate limited, waiting {wait}s...")
                time.sleep(wait)
                continue
            elif 'AccessDenied' in body:
                print("  Model access denied, no retry")
                return None
        except Exception as e:
            print(f"⚠ Generation error: {e}")

        if attempt < retries - 1:
            time.sleep(10)

    return None


def review_with_vl(image_path: str) -> bool:
    """用 qwen3-vl-flash 审查图片质量。返回 True=通过。"""
    try:
        from PIL import Image
        import base64
        import io

        # 缩小到 512px 减少传输量
        img = Image.open(image_path).convert('RGB').resize((512, 683))
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=80)
        b64 = base64.b64encode(buf.getvalue()).decode()

        payload = json.dumps({
            "model": VL_MODEL,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                {"type": "text", "text": "这是一张小红书封面图。检查：1)是否有明显畸形/扭曲 2)是否有乱码文字 3)整体是否美观可用。只回答PASS或FAIL加一个词原因。"}
            ]}],
            "max_tokens": 30
        }).encode('utf-8')

        req = urllib.request.Request(
            VL_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            }
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode('utf-8'))

        answer = data['choices'][0]['message']['content'].strip()
        passed = 'PASS' in answer.upper()
        print(f"✓ VL review: {'PASS' if passed else 'FAIL'} — {answer[:50]}")
        return passed

    except Exception as e:
        print(f"⚠ VL review error (treating as pass): {e}")
        return True  # 审图失败不阻塞发布


def create_cover_ai(title_lines, items, subtitle, tagline, output_path,
                    topic_id=None, theme_prompt=None):
    """
    创建 AI 背景 + 文字叠加的小红书封面。
    失败时自动回退到 SVG 方案。

    Args:
        title_lines: 标题行列表
        items: (emoji, title, desc) 元组列表
        subtitle: 副标题
        tagline: 底部标语
        output_path: 输出 PNG 路径
        topic_id: 话题ID（用于选择背景风格）
        theme_prompt: 自定义背景描述（覆盖 topic_id）

    Returns:
        output_path 或 fallback 路径
    """
    # Step 1: 确定背景 prompt
    if theme_prompt:
        bg_prompt = theme_prompt
    elif topic_id and topic_id in TOPIC_BG_STYLES:
        bg_prompt = TOPIC_BG_STYLES[topic_id]
    else:
        bg_prompt = DEFAULT_BG_STYLE

    # Step 2: 生成 AI 背景
    bg_path = output_path.replace('.png', '_ai_bg.png')
    result = generate_ai_background(bg_prompt, bg_path)

    if result is None:
        print("⚠ AI background failed, falling back to SVG")
        return _fallback_svg(title_lines, items, subtitle, tagline, output_path)

    # Step 3: 叠加文字（复用 image-gen-svg 的排版）
    try:
        from PIL import Image, ImageDraw
        # 导入 SVG 模块的文字绘制函数
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "image_gen_svg", os.path.join(SCRIPT_DIR, "image-gen-svg.py"))
        svg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(svg_mod)

        img = Image.open(bg_path).convert('RGB')
        if img.size != (WIDTH, HEIGHT):
            img = img.resize((WIDTH, HEIGHT), Image.LANCZOS)

        # 加半透明暗色遮罩确保文字可读
        overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
        draw_ov = ImageDraw.Draw(overlay)
        # 上半部分渐变遮罩（标题区域）
        for y in range(0, 500):
            alpha = int(160 * (1 - y / 500))
            draw_ov.line([(0, y), (WIDTH, y)], fill=(10, 10, 30, alpha))
        # 下半部分渐变遮罩（内容区域）
        for y in range(600, HEIGHT):
            alpha = int(140 * ((y - 600) / (HEIGHT - 600)))
            draw_ov.line([(0, y), (WIDTH, y)], fill=(10, 10, 30, alpha))

        img = img.convert('RGBA')
        img = Image.alpha_composite(img, overlay)
        img = img.convert('RGB')

        draw = ImageDraw.Draw(img)

        # 标题
        y = 140
        for line in title_lines:
            tw = svg_mod.text_w(draw, line, 60)
            svg_mod.draw_text(draw, ((WIDTH - tw) // 2, y), line, (255, 255, 255), 60)
            y += 78

        # 副标题
        y += 10
        tw = svg_mod.text_w(draw, subtitle, 28)
        svg_mod.draw_text(draw, ((WIDTH - tw) // 2, y), subtitle, (220, 220, 240), 28)
        y += 50

        # 分隔线
        draw.line([(WIDTH//2 - 150, y), (WIDTH//2 + 150, y)], fill=(255, 255, 255), width=2)
        y += 30

        # 条目
        for i, (emoji, title, desc) in enumerate(items):
            badge_size = 44
            badge_x = 80
            badge_y = y + 10
            draw.ellipse([badge_x, badge_y, badge_x+badge_size, badge_y+badge_size],
                         fill=(255, 100, 100))
            num_str = str(i+1)
            fl = svg_mod.get_font(24)
            bbox = draw.textbbox((0, 0), num_str, font=fl)
            nw, nh = bbox[2]-bbox[0], bbox[3]-bbox[1]
            draw.text((badge_x + badge_size//2 - nw//2, badge_y + badge_size//2 - nh//2 - 2),
                      num_str, fill=(255, 255, 255), font=fl)

            content_x = badge_x + badge_size + 20
            svg_mod.draw_text(draw, (content_x, y), f"{emoji} {title}", (255, 255, 255), 30)
            svg_mod.draw_text(draw, (content_x + 40, y + 38), desc, (200, 200, 220), 22)
            y += 90

        # CTA
        y += 30
        draw.line([(WIDTH//2 - 150, y), (WIDTH//2 + 150, y)], fill=(255, 255, 255), width=2)
        y += 25
        cta = '收藏起来，用到的时候翻出来看'
        tw = svg_mod.text_w(draw, cta, 32)
        svg_mod.draw_text(draw, ((WIDTH - tw) // 2, y), cta, (255, 200, 100), 32)
        y += 45
        tw = svg_mod.text_w(draw, tagline, 24)
        svg_mod.draw_text(draw, ((WIDTH - tw) // 2, y), tagline, (220, 220, 240), 24)

        img.save(output_path, 'PNG', optimize=True)
        print(f"✓ AI cover saved: {output_path} ({os.path.getsize(output_path)//1024}KB)")

    except Exception as e:
        print(f"⚠ Overlay error: {e}, falling back to SVG")
        return _fallback_svg(title_lines, items, subtitle, tagline, output_path)

    # Step 4: VL 审图
    if not review_with_vl(output_path):
        print("⚠ VL review failed, regenerating with SVG fallback")
        return _fallback_svg(title_lines, items, subtitle, tagline, output_path)

    # Cleanup
    try:
        os.unlink(bg_path)
    except:
        pass

    return output_path


def _fallback_svg(title_lines, items, subtitle, tagline, output_path):
    """回退到 SVG 方案。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "image_gen_svg", os.path.join(SCRIPT_DIR, "image-gen-svg.py"))
    svg_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svg_mod)
    return svg_mod.create_cover(title_lines, items, subtitle, tagline, output_path)


# ═══════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='AI Cover Generator')
    parser.add_argument('--title', default='2026年必知的\n5个AI效率工具')
    parser.add_argument('--topic', default='ai_coding')
    parser.add_argument('--output', default='/tmp/xhs_ai_cover_test.png')
    parser.add_argument('--prompt', default=None, help='Custom background prompt')
    args = parser.parse_args()

    title_lines = args.title.split('\n')
    items = [
        ('🤖', 'Claude Code', 'AI编程，一句话搞定'),
        ('🔍', 'Perplexity Pro', '搜索+AI，告别百度'),
        ('✍️', 'Cursor', '代码自动补全神器'),
        ('🎨', 'Midjourney V7', '一句话出专业海报'),
        ('🎬', 'Runway Gen-3', 'AI视频，一人顶团队'),
    ]

    result = create_cover_ai(
        title_lines=title_lines,
        items=items,
        subtitle='AI工具推荐 · 效率翻倍',
        tagline='关注我，每天分享AI干货',
        output_path=args.output,
        topic_id=args.topic,
        theme_prompt=args.prompt,
    )
    print(f"\nFinal: {result}")
