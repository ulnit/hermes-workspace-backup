"""
XHS Pro Cover Image Generator — Multi-theme, multi-style.
Every post gets a unique visual identity. Never boring.

Themes rotate automatically. Each theme has:
  - gradient background
  - accent color
  - decorative elements
  - typography treatment

Three-font rendering (Symbola + DejaVuSans + DroidSansFallbackFull) as always.

Usage:
    from image_gen_pro import create_cover
    create_cover(title_lines, items, subtitle, tagline, output_path, theme_name=None)
    # theme_name=None → random theme
    # theme_name='midnight' → force a specific theme
"""

from PIL import Image, ImageDraw, ImageFont
import os
import random
import math

FONT_CJK = '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'
FONT_LATIN = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_EMOJI = os.path.expanduser('~/.fonts/Symbola.ttf')
WIDTH, HEIGHT = 1080, 1440

# ═══════════════════════════════════════════
# THEME SYSTEM — 8 distinct color palettes
# ═══════════════════════════════════════════

THEMES = {
    'midnight': {
        'name': '极夜蓝',
        'bg_top': (0x1A, 0x1A, 0x2E),
        'bg_bot': (0x2A, 0x2A, 0x5E),
        'accent': (0xE9, 0x45, 0x60),       # hot red
        'accent2': (0xFF, 0x6B, 0x6B),      # light red
        'text_primary': (255, 255, 255),
        'text_secondary': (200, 200, 220),
        'text_dim': (140, 140, 170),
        'card_bg': (30, 30, 55, 180),
        'divider': (0xE9, 0x45, 0x60, 80),
        'glow': (0xE9, 0x45, 0x60, 30),
        'deco': 'bars',
    },
    'cyber': {
        'name': '赛博紫',
        'bg_top': (0x0D, 0x02, 0x21),
        'bg_bot': (0x1A, 0x0A, 0x3E),
        'accent': (0x00, 0xFF, 0x88),       # neon green
        'accent2': (0x00, 0xCC, 0x66),
        'text_primary': (255, 255, 255),
        'text_secondary': (200, 220, 210),
        'text_dim': (100, 160, 130),
        'card_bg': (20, 10, 50, 180),
        'divider': (0x00, 0xFF, 0x88, 80),
        'glow': (0x00, 0xFF, 0x88, 25),
        'deco': 'grid',
    },
    'sunset': {
        'name': '落日橙',
        'bg_top': (0x1C, 0x0C, 0x05),
        'bg_bot': (0x3E, 0x1A, 0x0A),
        'accent': (0xFF, 0x8C, 0x42),       # warm orange
        'accent2': (0xFF, 0xB3, 0x66),
        'text_primary': (255, 255, 255),
        'text_secondary': (240, 220, 200),
        'text_dim': (180, 150, 130),
        'card_bg': (50, 25, 15, 180),
        'divider': (0xFF, 0x8C, 0x42, 80),
        'glow': (0xFF, 0x8C, 0x42, 25),
        'deco': 'circles',
    },
    'forest': {
        'name': '森林绿',
        'bg_top': (0x0A, 0x18, 0x0A),
        'bg_bot': (0x12, 0x2E, 0x12),
        'accent': (0x4A, 0xDE, 0x80),       # fresh green
        'accent2': (0x86, 0xEF, 0xAC),
        'text_primary': (255, 255, 255),
        'text_secondary': (210, 230, 210),
        'text_dim': (130, 170, 130),
        'card_bg': (15, 35, 15, 180),
        'divider': (0x4A, 0xDE, 0x80, 80),
        'glow': (0x4A, 0xDE, 0x80, 25),
        'deco': 'leaves',
    },
    'ocean': {
        'name': '深海青',
        'bg_top': (0x08, 0x18, 0x2E),
        'bg_bot': (0x12, 0x2E, 0x4E),
        'accent': (0x22, 0xD3, 0xEE),       # cyan
        'accent2': (0x67, 0xE8, 0xF9),
        'text_primary': (255, 255, 255),
        'text_secondary': (200, 225, 235),
        'text_dim': (120, 170, 190),
        'card_bg': (15, 30, 55, 180),
        'divider': (0x22, 0xD3, 0xEE, 80),
        'glow': (0x22, 0xD3, 0xEE, 25),
        'deco': 'waves',
    },
    'rose': {
        'name': '玫瑰金',
        'bg_top': (0x1E, 0x0A, 0x14),
        'bg_bot': (0x3E, 0x1A, 0x2E),
        'accent': (0xF4, 0x72, 0xB6),       # pink
        'accent2': (0xFB, 0xA3, 0xD1),
        'text_primary': (255, 255, 255),
        'text_secondary': (240, 210, 225),
        'text_dim': (180, 140, 160),
        'card_bg': (50, 20, 40, 180),
        'divider': (0xF4, 0x72, 0xB6, 80),
        'glow': (0xF4, 0x72, 0xB6, 25),
        'deco': 'dots',
    },
    'amber': {
        'name': '琥珀金',
        'bg_top': (0x1A, 0x12, 0x05),
        'bg_bot': (0x3A, 0x28, 0x0A),
        'accent': (0xF5, 0x9E, 0x0B),       # amber
        'accent2': (0xFB, 0xBF, 0x24),
        'text_primary': (255, 255, 255),
        'text_secondary': (240, 230, 200),
        'text_dim': (170, 150, 110),
        'card_bg': (45, 30, 12, 180),
        'divider': (0xF5, 0x9E, 0x0B, 80),
        'glow': (0xF5, 0x9E, 0x0B, 25),
        'deco': 'diamonds',
    },
    'lavender': {
        'name': '薰衣草',
        'bg_top': (0x14, 0x0E, 0x24),
        'bg_bot': (0x28, 0x1A, 0x40),
        'accent': (0xA7, 0x8B, 0xFA),       # purple
        'accent2': (0xC4, 0xB5, 0xFD),
        'text_primary': (255, 255, 255),
        'text_secondary': (225, 215, 245),
        'text_dim': (150, 135, 185),
        'card_bg': (30, 18, 50, 180),
        'divider': (0xA7, 0x8B, 0xFA, 80),
        'glow': (0xA7, 0x8B, 0xFA, 25),
        'deco': 'stars',
    },
}


# ═══════════════════════════════════════════
# FONT ROUTING
# ═══════════════════════════════════════════

def pick_font(ch):
    cp = ord(ch)
    if (0x1F300 <= cp <= 0x1F9FF or 0x2600 <= cp <= 0x27BF or
        0x1F000 <= cp <= 0x1F02F or 0x1F0A0 <= cp <= 0x1F0FF or
        0x1F100 <= cp <= 0x1F64F or 0x1F680 <= cp <= 0x1F6FF or
        0x1F900 <= cp <= 0x1F9FF or 0x2700 <= cp <= 0x27BF or
        0x2300 <= cp <= 0x23FF):
        return FONT_EMOJI
    if (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
        0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF or
        0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF or
        0xFE30 <= cp <= 0xFE4F):
        return FONT_CJK
    return FONT_LATIN


def draw_text(draw, xy, text, fill, font_size, align='left'):
    """Draw text with per-character font selection."""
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
    """Measure mixed-font text width."""
    w = 0
    fonts = {}
    for ch in text:
        font_key = pick_font(ch)
        if font_key not in fonts:
            fonts[font_key] = ImageFont.truetype(font_key, font_size)
        bbox = draw.textbbox((0, 0), ch, font=fonts[font_key])
        w += bbox[2] - bbox[0]
    return w


def draw_centered_text(draw, y, text, fill, font_size):
    """Draw text centered horizontally, return bottom y."""
    tw = text_w(draw, text, font_size)
    x = (WIDTH - tw) // 2
    draw_text(draw, (x, y), text, fill, font_size)
    return y + font_size + 10


# ═══════════════════════════════════════════
# GRADIENT & DECORATIONS
# ═══════════════════════════════════════════

def make_gradient(draw, theme):
    """Smooth vertical gradient background."""
    bg_top = theme['bg_top']
    bg_bot = theme['bg_bot']
    for y in range(0, HEIGHT, 2):
        t = y / HEIGHT
        r = int(bg_top[0] + t * (bg_bot[0] - bg_top[0]))
        g = int(bg_top[1] + t * (bg_bot[1] - bg_top[1]))
        b = int(bg_top[2] + t * (bg_bot[2] - bg_top[2]))
        draw.rectangle([0, y, WIDTH, y+1], fill=(r, g, b))


def draw_decorations(draw, theme):
    """Add theme-specific decorative elements."""
    deco = theme['deco']
    accent = theme['accent']
    glow = theme['glow']
    
    if deco == 'bars':
        # Top accent bar + subtle side bars
        draw.rectangle([0, 0, WIDTH, 6], fill=accent)
        for i in range(3):
            y = 300 + i * 250
            draw.rectangle([0, y, 4, y+80], fill=accent + (40,))
    
    elif deco == 'grid':
        # Subtle grid lines
        for x in range(60, WIDTH, 120):
            draw.line([(x, 0), (x, HEIGHT)], fill=glow, width=1)
        for y in range(60, HEIGHT, 120):
            draw.line([(0, y), (WIDTH, y)], fill=glow, width=1)
        draw.rectangle([0, 0, WIDTH, 4], fill=accent)
    
    elif deco == 'circles':
        # Floating circles
        for cx, cy, r, alpha in [(120, 200, 80, 15), (960, 400, 50, 12),
                                   (200, 900, 60, 10), (880, 1100, 70, 15)]:
            draw.ellipse([cx-r, cy-r, cx+r, cy+r], outline=accent + (alpha,), width=2)
        draw.rectangle([0, 0, WIDTH, 6], fill=accent)
    
    elif deco == 'leaves':
        # Organic leaf-like curves
        for y in range(150, HEIGHT-150, 200):
            points = [(0, y), (WIDTH//2, y-30), (WIDTH, y)]
            draw.line(points, fill=accent + (15,), width=3)
        draw.rectangle([0, 0, WIDTH, 4], fill=accent)
    
    elif deco == 'waves':
        # Wave pattern
        for i in range(6):
            y = 200 + i * 220
            amp = 15
            points = []
            for x in range(0, WIDTH, 20):
                py = y + int(amp * math.sin(x / 60 + i))
                points.append((x, py))
            draw.line(points, fill=accent + (20,), width=2)
        draw.rectangle([0, 0, WIDTH, 4], fill=accent)
    
    elif deco == 'dots':
        # Scattered dots
        for x in range(80, WIDTH, 120):
            for y in range(80, HEIGHT, 150):
                if (x + y) % 3 == 0:
                    draw.ellipse([x-2, y-2, x+2, y+2], fill=accent + (30,))
        draw.rectangle([0, 0, WIDTH, 6], fill=accent)
    
    elif deco == 'diamonds':
        # Diamond shapes
        for cx, cy, s in [(200, 250, 20), (880, 400, 15), (150, 1000, 18), (930, 1100, 22)]:
            pts = [(cx, cy-s), (cx+s, cy), (cx, cy+s), (cx-s, cy)]
            draw.polygon(pts, outline=accent + (40,), fill=accent + (8,))
        draw.rectangle([0, 0, WIDTH, 4], fill=accent)
    
    elif deco == 'stars':
        # Tiny star-like crosses
        for cx, cy in [(100, 180), (950, 250), (150, 800), (900, 1000), (500, 1300)]:
            draw.line([(cx-8, cy), (cx+8, cy)], fill=accent + (30,), width=2)
            draw.line([(cx, cy-8), (cx, cy+8)], fill=accent + (30,), width=2)
        draw.rectangle([0, 0, WIDTH, 4], fill=accent)


# ═══════════════════════════════════════════
# CARD-BASED LAYOUT
# ═══════════════════════════════════════════

def draw_card(draw, x, y, w, h, theme, radius=16):
    """Draw a glass-morphism card."""
    card_bg = theme['card_bg']
    # Background
    draw.rounded_rectangle([x, y, x+w, y+h], radius=radius, fill=card_bg)
    # Subtle border
    draw.rounded_rectangle([x, y, x+w, y+h], radius=radius,
                           outline=theme['accent'] + (40,), width=2)


def draw_number_badge(draw, x, y, number, theme, size=48):
    """Draw a stylish numbered badge."""
    accent = theme['accent']
    accent2 = theme['accent2']
    # Outer glow circle
    draw.ellipse([x-2, y-2, x+size+2, y+size+2], fill=accent + (20,))
    # Filled circle
    draw.ellipse([x, y, x+size, y+size], fill=accent + (200,))
    # Number
    num_str = str(number)
    fl = ImageFont.truetype(FONT_LATIN, 28)
    bbox = draw.textbbox((0, 0), num_str, font=fl)
    nw, nh = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text((x + size//2 - nw//2, y + size//2 - nh//2 - 2),
              num_str, fill=(255, 255, 255), font=fl)


# ═══════════════════════════════════════════
# MAIN LAYOUT
# ═══════════════════════════════════════════

def draw_title_section(draw, title_lines, theme):
    """Draw the title area with accent bar."""
    y = 140
    
    # Draw each title line
    for i, line in enumerate(title_lines):
        tw = text_w(draw, line, 62)
        x = (WIDTH - tw) // 2
        draw_text(draw, (x, y), line, theme['text_primary'], 62)
        y += 80
    
    y += 10
    # Accent bar under title
    bar_w = 100
    bar_h = 5
    draw.rounded_rectangle([(WIDTH-bar_w)//2, y, (WIDTH+bar_w)//2, y+bar_h],
                           radius=3, fill=theme['accent'])
    
    return y + 30


def draw_subtitle(draw, y, subtitle, theme):
    """Draw subtitle with accent color."""
    y = draw_centered_text(draw, y, subtitle, theme['accent2'], 30)
    return y + 20


def draw_divider_line(draw, y, theme, width_pct=0.7):
    """Draw a subtle horizontal divider."""
    dw = int(WIDTH * width_pct)
    x = (WIDTH - dw) // 2
    draw.line([(x, y), (x + dw, y)], fill=theme['divider'], width=2)
    return y + 25


def draw_items_section(draw, items, theme, start_y=460):
    """Draw the numbered items with card-like styling."""
    y = start_y
    card_x = 80
    card_w = WIDTH - 160
    
    for i, (emoji, title, desc) in enumerate(items):
        card_h = 105
        card_y = y
        
        # Card background
        draw_card(draw, card_x, card_y, card_w, card_h, theme, radius=14)
        
        # Number badge
        badge_x = card_x + 20
        badge_y = card_y + (card_h - 48) // 2
        draw_number_badge(draw, badge_x, badge_y, i+1, theme)
        
        # Emoji
        emoji_x = badge_x + 65
        draw_text(draw, (emoji_x, card_y + 12), emoji, theme['text_primary'], 32)
        
        # Title
        title_x = emoji_x + 50
        draw_text(draw, (title_x, card_y + 12), title, theme['text_primary'], 32)
        
        # Description
        draw_text(draw, (title_x, card_y + 52), desc, theme['text_dim'], 24)
        
        y += card_h + 16
    
    return y


def draw_cta_section(draw, y, theme):
    """Draw the call-to-action footer."""
    y += 30
    draw_divider_line(draw, y, theme)
    y += 30
    
    # CTA text
    cta_text = '收藏起来，用到的时候翻出来看'
    y = draw_centered_text(draw, y, cta_text, theme['accent'], 36)
    y += 8
    
    # Tagline
    tagline = '关注我，每天分享AI效率技巧'
    draw_centered_text(draw, y, tagline, theme['text_secondary'], 26)


# ═══════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════

def create_cover(title_lines, items, subtitle, tagline, output_path, theme_name=None):
    """
    Create a pro XHS cover image.
    
    Args:
        title_lines: list of title line strings
        items: list of (emoji, title, description) tuples (5 items)
        subtitle: subtitle string (shown in accent color)
        tagline: bottom tagline string
        output_path: where to save the PNG
        theme_name: None for random, or one of THEMES keys
    """
    # Pick theme
    if theme_name and theme_name in THEMES:
        theme = THEMES[theme_name]
    else:
        theme_name = random.choice(list(THEMES.keys()))
        theme = THEMES[theme_name]
    
    # Create image
    img = Image.new('RGB', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)
    
    # Background gradient
    make_gradient(draw, theme)
    
    # Decorative elements
    draw_decorations(draw, theme)
    
    # Title
    next_y = draw_title_section(draw, title_lines, theme)
    
    # Subtitle
    next_y = draw_subtitle(draw, next_y, subtitle, theme)
    
    # Divider
    next_y = draw_divider_line(draw, next_y, theme)
    
    # Items
    next_y = draw_items_section(draw, items, theme, next_y + 10)
    
    # CTA
    draw_cta_section(draw, next_y, theme)
    
    # Save
    img.save(output_path, 'PNG', optimize=True)
    size_kb = os.path.getsize(output_path) // 1024
    print(f'✓ {output_path} | theme={theme_name} ({theme["name"]}) | {size_kb}KB')
    return output_path


# ═══════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════

if __name__ == '__main__':
    # Quick demo: generate one of each theme
    for tname in THEMES:
        create_cover(
            title_lines=['用AI把8小时工作', '压缩到4小时'],
            items=[
                ('🤖', 'AI写周报日报', '输入关键词，5分钟生成'),
                ('📝', 'AI会议纪要', '录音转文字+提炼重点'),
                ('📊', 'AI处理表格', '一句话分析数据做图表'),
                ('📚', 'AI阅读助手', '长文档一键总结摘要'),
                ('✉️', 'AI邮件助手', '自动润色+多语言翻译'),
            ],
            subtitle='打工人效率翻倍秘籍 🔥',
            tagline='关注我，每天分享AI效率技巧 ⚡',
            output_path=os.path.expanduser(f'~/xhs_demo_{tname}.png'),
            theme_name=tname,
        )
    print('All 8 themes generated!')