"""
XHS Cover Image Generator — THREE-FONT VERSION.

CRITICAL: Symbola for emoji, DejaVuSans for Latin/numbers/symbols,
DroidSansFallbackFull for CJK. Each font handles its character class.

Font sources:
  - Symbola: ~/.fonts/Symbola.ttf (install: apt-get download fonts-symbola,
    dpkg-deb -x, cp to ~/.fonts/, fc-cache -f)
  - DejaVuSans: /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf (system)
  - DroidSansFallbackFull: /usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf (system)

Usage:
    from image_gen_mixed import create_cover
    create_cover(title_lines, items, cta, tagline, output_path)
"""

from PIL import Image, ImageDraw, ImageFont
import os

FONT_CJK = '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'
FONT_LATIN = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_EMOJI = os.path.expanduser('~/.fonts/Symbola.ttf')
WIDTH, HEIGHT = 1080, 1440
ACCENT = (0xE9, 0x45, 0x60)
WHITE = (255, 255, 255)
DIM = (200, 200, 220)
GOLD = (0xFF, 0xD7, 0x00)
BG_TOP = (0x1A, 0x1A, 0x2E)
BG_BOT = (0x2A, 0x2A, 0x5E)


def pick_font(ch):
    """Route each character to the right font"""
    cp = ord(ch)
    # Emoji/symbols → Symbola
    if (0x1F300 <= cp <= 0x1F9FF or 0x2600 <= cp <= 0x27BF or
        0x1F000 <= cp <= 0x1F02F or 0x1F0A0 <= cp <= 0x1F0FF or
        0x1F100 <= cp <= 0x1F64F or 0x1F680 <= cp <= 0x1F6FF or
        0x1F900 <= cp <= 0x1F9FF or 0x2700 <= cp <= 0x27BF or
        0x2300 <= cp <= 0x23FF):
        return FONT_EMOJI
    # CJK → DroidSansFallbackFull
    if (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
        0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF or
        0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF or
        0xFE30 <= cp <= 0xFE4F):
        return FONT_CJK
    # Everything else → DejaVuSans
    return FONT_LATIN


def draw_text(draw, xy, text, fill, font_size):
    """Draw text with per-character font selection"""
    x, y = xy
    fonts = {}
    buf = ''
    last_font = None
    
    for ch in text:
        font_key = pick_font(ch)
        if font_key not in fonts:
            fonts[font_key] = ImageFont.truetype(font_key, font_size)
        font = fonts[font_key]
        
        if last_font is None:
            last_font = font_key
            buf = ch
        elif font_key == last_font:
            buf += ch
        else:
            f = fonts[last_font]
            draw.text((x, y), buf, fill=fill, font=f)
            bbox = draw.textbbox((0, 0), buf, font=f)
            x += bbox[2] - bbox[0]
            last_font = font_key
            buf = ch
    
    if buf:
        f = fonts[last_font]
        draw.text((x, y), buf, fill=fill, font=f)


def text_w(draw, text, font_size):
    """Measure mixed-font text width"""
    w = 0
    fonts = {}
    for ch in text:
        font_key = pick_font(ch)
        if font_key not in fonts:
            fonts[font_key] = ImageFont.truetype(font_key, font_size)
        bbox = draw.textbbox((0, 0), ch, font=fonts[font_key])
        w += bbox[2] - bbox[0]
    return w


def make_gradient(draw):
    for y in range(0, HEIGHT, 2):
        t = y / HEIGHT
        r = int(BG_TOP[0] + t * (BG_BOT[0] - BG_TOP[0]))
        g = int(BG_TOP[1] + t * (BG_BOT[1] - BG_TOP[1]))
        b = int(BG_TOP[2] + t * (BG_BOT[2] - BG_TOP[2]))
        draw.rectangle([0, y, WIDTH, y+1], fill=(r, g, b))


def draw_accent_bar(draw, y=0):
    draw.rectangle([0, y, WIDTH, y+8], fill=ACCENT)


def draw_centered_title(draw, lines, start_y=120, size=60):
    y = start_y
    for line in lines:
        tw = text_w(draw, line, size)
        draw_text(draw, ((WIDTH - tw)//2, y), line, WHITE, size)
        y += 85
    return y


def draw_centered_sub(draw, text, y, size=30, color=ACCENT):
    tw = text_w(draw, text, size)
    draw_text(draw, ((WIDTH - tw)//2, y), text, color, size)
    return y + 50


def draw_divider(draw, y):
    draw.line([(120, y), (WIDTH-120, y)], fill=ACCENT + (100,), width=2)
    return y + 30


def draw_points(draw, points, start_y=400):
    y = start_y
    for i, (emoji, title, desc) in enumerate(points):
        cx, cy = 130, y + 35
        r = 22
        draw.ellipse([cx-r, cy-r, cx+r, cy+r], outline=ACCENT, width=3)
        num = str(i+1)
        fl = ImageFont.truetype(FONT_LATIN, 34)
        bbox = draw.textbbox((0, 0), num, font=fl)
        nw, nh = bbox[2]-bbox[0], bbox[3]-bbox[1]
        draw.text((cx - nw//2, cy - nh//2 - 2), num, fill=ACCENT, font=fl)
        # Emoji via Symbola
        draw_text(draw, (170, y + 5), emoji, WHITE, 34)
        # Title
        draw_text(draw, (230, y + 5), title, WHITE, 34)
        # Description
        draw_text(draw, (230, y + 45), desc, DIM, 26)
        y += 115
    return y


def draw_cta(draw, text, tagline):
    y = HEIGHT - 260
    draw.line([(120, y), (WIDTH-120, y)], fill=ACCENT + (100,), width=2)
    tw = text_w(draw, text, 38)
    draw_text(draw, ((WIDTH - tw)//2, y + 35), text, ACCENT, 38)
    tw = text_w(draw, tagline, 28)
    draw_text(draw, ((WIDTH - tw)//2, y + 90), tagline, DIM, 28)


def create_cover(title_lines, items, cta, tagline, output_path):
    """Main entry point for creating an XHS cover image."""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)
    make_gradient(draw)
    draw_accent_bar(draw)
    draw_centered_title(draw, title_lines)
    draw_centered_sub(draw, cta, 290, 30)
    draw_divider(draw, 340)
    draw_points(draw, items)
    draw_cta(draw, '收藏起来，用到的时候翻出来看', tagline)
    img.save(output_path, 'PNG', optimize=True)
    return output_path


if __name__ == '__main__':
    create_cover(
        title_lines=['2026年一定要知道的', '5个免费AI工具'],
        items=[
            ('🔧', 'AI编程助手', 'Cursor / Windsurf 免费版'),
            ('🎨', 'AI设计工具', 'Canva AI / 即时AI'),
            ('📝', 'AI写作神器', 'Claude / Kimi 免费额度'),
            ('🎬', 'AI视频剪辑', '剪映AI / CapCut'),
            ('🤖', 'AI自动化', 'Make / n8n 社区版'),
        ],
        cta='全部免费 . 现在就能用 ✨',
        tagline='关注我，每天分享免费AI工具 💡',
        output_path=os.path.expanduser('~/xhs_post.png'),
    )
    print('Cover image created with Symbola+DejaVuSans+DroidSansFallbackFull.')