"\"\"
XHS Cover Image Generator — MIXED FONT, NO EMOJI, NO BRACKETS.

CRITICAL RULES (Pi-specific):
1. DejaVuSans for Latin/numbers/symbols, DroidSansFallbackFull for CJK
2. NO emoji — Pi has no emoji font, they render as □
3. NO brackets as icons — vision model reads [写] as □

Creates a 1080x1440 PNG cover image for Xiaohongshu posts.
\"\"\"

from PIL import Image, ImageDraw, ImageFont
import os

FONT_CJK = '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'
FONT_LATIN = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
WIDTH, HEIGHT = 1080, 1440
ACCENT = '#e94560'
BG_TOP = '#1a1a2e'
BG_BOTTOM = '#2a2a5e'


def create_cover(title_lines: list[str], items: list[tuple[str, str]], cta: str, tagline: str, output_path: str):
    \"\"\"
    Args:
        title_lines: Title text split into lines (e.g. ['2026年一定要知道的', '5个免费AI工具'])
        items: List of (title, subtitle) tuples — NO emoji, NO brackets
        cta: Bottom call-to-action text
        tagline: Small tagline below CTA (e.g. '关注我，每天分享免费AI工具')
        output_path: Where to save the PNG
    \"\"\"
    img = Image.new('RGB', (WIDTH, HEIGHT), BG_TOP)
    draw = ImageDraw.Draw(img)

    title_font_cjk = ImageFont.truetype(FONT_CJK, 60)
    title_font_latin = ImageFont.truetype(FONT_LATIN, 60)
    body_font_cjk = ImageFont.truetype(FONT_CJK, 34)
    body_font_latin = ImageFont.truetype(FONT_LATIN, 34)
    small_font_cjk = ImageFont.truetype(FONT_CJK, 26)
    small_font_latin = ImageFont.truetype(FONT_LATIN, 26)
    cta_font_cjk = ImageFont.truetype(FONT_CJK, 38)
    cta_font_latin = ImageFont.truetype(FONT_LATIN, 38)
    tag_font_cjk = ImageFont.truetype(FONT_CJK, 28)
    tag_font_latin = ImageFont.truetype(FONT_LATIN, 28)

    # Gradient background
    for y in range(0, HEIGHT, 2):
        r = int(26 + (y / HEIGHT) * 30)
        g = int(26 + (y / HEIGHT) * 20)
        b = int(46 + (y / HEIGHT) * 50)
        draw.rectangle([0, y, WIDTH, y + 1], fill=(r, g, b))

    # Top decorative accent bar
    draw.rectangle([0, 0, WIDTH, 8], fill=ACCENT)

    # Title
    y_pos = 120
    for line in title_lines:
        # Measure mixed text width
        tw = _text_width(draw, line, title_font_cjk, title_font_latin)
        _draw_mixed(draw, ((WIDTH - tw) // 2, y_pos), line, '#ffffff', title_font_cjk, title_font_latin)
        y_pos += 85

    # Subtitle / CTA preview
    tw = _text_width(draw, cta, cta_font_cjk, cta_font_latin)
    _draw_mixed(draw, ((WIDTH - tw) // 2, y_pos + 10), cta, ACCENT, cta_font_cjk, cta_font_latin)
    y_pos += 70

    # Divider
    draw.line([(120, y_pos), (WIDTH - 120, y_pos)], fill=ACCENT + (100,), width=2)
    y_pos += 40

    # Items
    for i, (title, desc) in enumerate(items):
        # Number circle
        cx, cy = 130, y_pos + 35
        r = 22
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ACCENT, width=3)
        num = str(i + 1)
        bbox = draw.textbbox((0, 0), num, font=body_font_latin)
        nw, nh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - nw // 2, cy - nh // 2 - 2), num, fill=ACCENT, font=body_font_latin)
        # Title
        _draw_mixed(draw, (180, y_pos + 5), title, '#ffffff', body_font_cjk, body_font_latin)
        # Description
        _draw_mixed(draw, (180, y_pos + 45), desc, '#c8c8e6', small_font_cjk, small_font_latin)
        y_pos += 115

    # Bottom CTA
    y_pos = HEIGHT - 260
    draw.line([(120, y_pos), (WIDTH - 120, y_pos)], fill=ACCENT + (100,), width=2)
    tw = _text_width(draw, '收藏起来，用到的时候翻出来看', cta_font_cjk, cta_font_latin)
    _draw_mixed(draw, ((WIDTH - tw) // 2, y_pos + 35), '收藏起来，用到的时候翻出来看', ACCENT, cta_font_cjk, cta_font_latin)
    tw = _text_width(draw, tagline, tag_font_cjk, tag_font_latin)
    _draw_mixed(draw, ((WIDTH - tw) // 2, y_pos + 90), tagline, '#c8c8e6', tag_font_cjk, tag_font_latin)

    img.save(output_path, quality=95)
    return output_path


def _is_cjk(ch):
    cp = ord(ch)
    return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
            0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF or
            0x2F800 <= cp <= 0x2FA1F or 0x3000 <= cp <= 0x303F or
            0xFF00 <= cp <= 0xFFEF or 0xFE30 <= cp <= 0xFE4F)


def _text_width(draw, text, fc, fl):
    w = 0
    buf = ''
    for ch in text:
        if _is_cjk(ch) or not ch.isascii() or ch in '，。！？、：；（）【】《》':
            if buf:
                bbox = draw.textbbox((0, 0), buf, font=fl)
                w += bbox[2] - bbox[0]
                buf = ''
            bbox = draw.textbbox((0, 0), ch, font=fc)
            w += bbox[2] - bbox[0]
        else:
            buf += ch
    if buf:
        bbox = draw.textbbox((0, 0), buf, font=fl)
        w += bbox[2] - bbox[0]
    return w


def _draw_mixed(draw, xy, text, fill, fc, fl):
    x, y = xy
    buf = ''
    for ch in text:
        if _is_cjk(ch) or not ch.isascii() or ch in '，。！？、：；（）【】《》':
            if buf:
                draw.text((x, y), buf, fill=fill, font=fl)
                bbox = draw.textbbox((0, 0), buf, font=fl)
                x += bbox[2] - bbox[0]
                buf = ''
            draw.text((x, y), ch, fill=fill, font=fc)
            bbox = draw.textbbox((0, 0), ch, font=fc)
            x += bbox[2] - bbox[0]
        else:
            buf += ch
    if buf:
        draw.text((x, y), buf, fill=fill, font=fl)


if __name__ == '__main__':
    # Example usage
    create_cover(
        title_lines=['2026年一定要知道的', '5个免费AI工具'],
        items=[
            ('AI编程助手', 'Cursor / Windsurf 免费版'),
            ('AI设计工具', 'Canva AI / 即时AI'),
            ('AI写作神器', 'Claude / Kimi 免费额度'),
            ('AI视频剪辑', '剪映AI / CapCut'),
            ('AI自动化', 'Make / n8n 社区版'),
        ],
        cta='全部免费 . 现在就能用',
        tagline='关注我，每天分享免费AI工具',
        output_path=os.path.expanduser('~/xhs_post.png'),
    )
    print('Cover image created with mixed fonts.')