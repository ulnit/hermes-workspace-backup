"""
XHS Cover Image Generator — SVG Background + PIL Overlay

流程:
  1. 随机生成SVG背景代码（基于主题描述）
  2. 用PIL渲染SVG为PNG
  3. PIL叠加文字内容

Usage:
    from image_gen_svg import create_cover
    create_cover(title, items, subtitle, tagline, output_path, theme_prompt=None)
"""

import os
import sys
import random
import tempfile

from PIL import Image, ImageDraw, ImageFont

# ── Configuration ─────────────────────────────────────────
# Single font for everything: CJK + Latin + numbers + symbols + most emoji
FONT_PATH = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FONT_INDEX = 3  # Noto Sans CJK SC
WIDTH, HEIGHT = 1080, 1440


def _generate_svg_background(theme_prompt: str = None) -> str:
    """Generate a random SVG background."""
    
    if theme_prompt is None:
        themes = [
            "cyberpunk_neon",
            "minimal_gradient", 
            "sunset_warm",
            "ocean_deep",
            "forest_nature",
            "galaxy_space",
            "retro_wave",
            "abstract_art",
        ]
        theme_prompt = random.choice(themes)
    
    # Color schemes
    color_schemes = {
        "cyberpunk_neon": {
            "bg1": "#0f0c29", "bg2": "#302b63", "bg3": "#24243e",
            "accent1": "#ff00ff", "accent2": "#00ffff", "accent3": "#ff6b6b"
        },
        "minimal_gradient": {
            "bg1": "#1a1a2e", "bg2": "#16213e", "bg3": "#0f3460",
            "accent1": "#e94560", "accent2": "#f7d794", "accent3": "#4ecdc4"
        },
        "sunset_warm": {
            "bg1": "#2c1a1a", "bg2": "#4a2c2c", "bg3": "#6b3e3e",
            "accent1": "#ff8c42", "accent2": "#ffb366", "accent3": "#ffd699"
        },
        "ocean_deep": {
            "bg1": "#0a1628", "bg2": "#1a3a5c", "bg3": "#2d5a7b",
            "accent1": "#22d3ee", "accent2": "#67e8f9", "accent3": "#a5f3fc"
        },
        "forest_nature": {
            "bg1": "#0a1f0a", "bg2": "#1a3a1a", "bg3": "#2d5a2d",
            "accent1": "#4ade80", "accent2": "#86efac", "accent3": "#bbf7d0"
        },
        "galaxy_space": {
            "bg1": "#0a0a1f", "bg2": "#1a1a3e", "bg3": "#2d2d5a",
            "accent1": "#a78bfa", "accent2": "#c4b5fd", "accent3": "#ddd6fe"
        },
        "retro_wave": {
            "bg1": "#1a0b2e", "bg2": "#2d1b4e", "bg3": "#4a1c6e",
            "accent1": "#f472b6", "accent2": "#f9a8d4", "accent3": "#fbcfe8"
        },
        "abstract_art": {
            "bg1": "#1b1b1b", "bg2": "#2d2d2d", "bg3": "#404040",
            "accent1": "#00ff88", "accent2": "#00cc66", "accent3": "#66ffaa"
        },
    }
    
    scheme = color_schemes.get(theme_prompt, color_schemes["cyberpunk_neon"])
    
    # Random decoration elements
    decorations = []
    
    # Add gradient orbs
    num_orbs = random.randint(2, 4)
    for i in range(num_orbs):
        cx = random.randint(-100, WIDTH + 100)
        cy = random.randint(-100, HEIGHT + 100)
        r = random.randint(150, 400)
        color = scheme[f"accent{random.randint(1, 3)}"]
        opacity = random.uniform(0.15, 0.35)
        decorations.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="{opacity}" filter="blur(60px)"/>')
    
    # Add geometric shapes
    num_shapes = random.randint(3, 6)
    for i in range(num_shapes):
        shape_type = random.choice(['rect', 'circle', 'polygon'])
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        size = random.randint(50, 200)
        color = scheme[f"accent{random.randint(1, 3)}"]
        opacity = random.uniform(0.05, 0.15)
        
        if shape_type == 'rect':
            decorations.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{color}" opacity="{opacity}" transform="rotate({random.randint(0, 360)} {x+size//2} {y+size//2})"/>')
        elif shape_type == 'circle':
            decorations.append(f'<circle cx="{x}" cy="{y}" r="{size//2}" fill="{color}" opacity="{opacity}"/>')
        else:
            points = f"{x},{y} {x+size},{y+size//2} {x+size//2},{y+size}"
            decorations.append(f'<polygon points="{points}" fill="{color}" opacity="{opacity}"/>')
    
    # Add grid lines
    if random.random() > 0.5:
        grid_color = scheme["accent1"]
        grid_opacity = random.uniform(0.03, 0.08)
        grid_spacing = random.randint(40, 80)
        grid_lines = []
        for x in range(0, WIDTH + 1, grid_spacing):
            grid_lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{HEIGHT}" stroke="{grid_color}" stroke-width="1" opacity="{grid_opacity}"/>')
        for y in range(0, HEIGHT + 1, grid_spacing):
            grid_lines.append(f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="{grid_color}" stroke-width="1" opacity="{grid_opacity}"/>')
        decorations.extend(grid_lines)
    
    # Add particles
    num_particles = random.randint(20, 50)
    for _ in range(num_particles):
        px = random.randint(0, WIDTH)
        py = random.randint(0, HEIGHT)
        pr = random.randint(1, 4)
        color = scheme["accent2"]
        opacity = random.uniform(0.2, 0.6)
        decorations.append(f'<circle cx="{px}" cy="{py}" r="{pr}" fill="{color}" opacity="{opacity}"/>')
    
    # Add wave pattern
    if random.random() > 0.5:
        wave_color = scheme["accent1"]
        wave_opacity = random.uniform(0.05, 0.1)
        wave_path = f'M0,{HEIGHT} '
        for x in range(0, WIDTH + 1, 20):
            y = HEIGHT - 100 + int(30 * (1 if x % 40 == 0 else -1))
            wave_path += f'L{x},{y} '
        wave_path += f'L{WIDTH},{HEIGHT} Z'
        decorations.append(f'<path d="{wave_path}" fill="{wave_color}" opacity="{wave_opacity}"/>')
    
    # Build SVG
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:{scheme['bg1']};stop-opacity:1" />
      <stop offset="50%" style="stop-color:{scheme['bg2']};stop-opacity:1" />
      <stop offset="100%" style="stop-color:{scheme['bg3']};stop-opacity:1" />
    </linearGradient>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="60" />
    </filter>
  </defs>
  <rect width="100%" height="100%" fill="url(#bgGrad)"/>
  {chr(10).join(decorations)}
</svg>'''
    
    return svg


def _render_svg_to_png(svg_code: str, output_path: str) -> str:
    """Render SVG to PNG using cairosvg."""
    
    # Try cairosvg first
    try:
        import cairosvg
        cairosvg.svg2png(bytestring=svg_code.encode('utf-8'), write_to=output_path, output_width=WIDTH, output_height=HEIGHT)
        return output_path
    except ImportError:
        pass
    except Exception as e:
        print(f"CairoSVG error: {e}")
    
    # Fallback: save SVG and use subprocess cairosvg
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.svg', delete=False, encoding='utf-8') as f:
            f.write(svg_code)
            svg_path = f.name
        
        import subprocess
        result = subprocess.run(
            ['/usr/bin/python3', '-m', 'cairosvg', svg_path, '-o', output_path, '-W', str(WIDTH), '-H', str(HEIGHT)],
            capture_output=True, text=True
        )
        
        import os
        os.unlink(svg_path)
        
        if result.returncode == 0 and os.path.exists(output_path):
            return output_path
    except Exception as e:
        print(f"Subprocess SVG rendering failed: {e}")
    
    return None


def _generate_background(theme_prompt: str, output_path: str) -> str:
    """Generate background image using SVG."""
    
    # Generate SVG
    svg_code = _generate_svg_background(theme_prompt)
    
    # Render to PNG
    result = _render_svg_to_png(svg_code, output_path)
    
    if result and os.path.exists(output_path):
        return output_path
    
    # Fallback: generate with PIL
    print("Falling back to PIL gradient background")
    img = Image.new('RGB', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(20 + t * 40)
        g = int(15 + t * 35)
        b = int(30 + t * 50)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))
    img.save(output_path)
    return output_path


# ═══════════════════════════════════════════
# FONT & TEXT — Noto Sans CJK SC + Symbola fallback for emoji
# ═══════════════════════════════════════════

SYMBOLA_PATH = os.path.expanduser('~/.fonts/Symbola.ttf')


def get_font(size):
    """Return a single Noto Sans CJK SC font at the given size."""
    return ImageFont.truetype(FONT_PATH, size, index=FONT_INDEX)


def _get_symbola(size):
    """Return Symbola font (B&W emoji/symbol) or None if unavailable."""
    try:
        return ImageFont.truetype(SYMBOLA_PATH, size)
    except Exception:
        return None


def _is_emoji(ch):
    """Check if a character is an emoji/symbol that needs Symbola."""
    cp = ord(ch)
    return (
        0x1F300 <= cp <= 0x1FAFF or   # Misc Symbols & Pictographs, Emoticons, etc.
        0x2600 <= cp <= 0x27BF or     # Misc Symbols, Dingbats (⚡✨✂✍🎨…)
        0x2300 <= cp <= 0x23FF or     # Misc Technical (⚙⏰…)
        0x2B00 <= cp <= 0x2BFF or     # Misc Symbols and Arrows
        0xFE00 <= cp <= 0xFE0F or     # Variation selectors
        0x200D == cp or               # ZWJ
        0x2190 <= cp <= 0x21FF or     # Arrows
        0x2460 <= cp <= 0x24FF or     # Enclosed alphanumerics
        0x25A0 <= cp <= 0x25FF        # Geometric shapes
    )


def draw_text(draw, xy, text, fill, font_size, align='left'):
    """Draw text with per-char font switching: CJK for normal, Symbola for emoji."""
    font = get_font(font_size)
    symbola = _get_symbola(font_size)
    x, y = xy

    for ch in text:
        if symbola and _is_emoji(ch):
            draw.text((x, y), ch, fill=fill, font=symbola)
            bbox = symbola.getbbox(ch)
            x += bbox[2] - bbox[0]
        else:
            draw.text((x, y), ch, fill=fill, font=font)
            bbox = font.getbbox(ch)
            x += bbox[2] - bbox[0]


def text_w(draw, text, font_size):
    """Calculate text width with per-char font switching."""
    font = get_font(font_size)
    symbola = _get_symbola(font_size)
    total = 0
    for ch in text:
        f = symbola if (symbola and _is_emoji(ch)) else font
        bbox = f.getbbox(ch)
        total += bbox[2] - bbox[0]
    return total


def draw_centered_text(draw, y, text, fill, font_size):
    tw = text_w(draw, text, font_size)
    x = (WIDTH - tw) // 2
    draw_text(draw, (x, y), text, fill, font_size)
    return y + font_size + 10


# ═══════════════════════════════════════════
# MAIN GENERATOR
# ═══════════════════════════════════════════

def create_cover(title_lines, items, subtitle, tagline, output_path, theme_prompt=None, style_config=None):
    """
    Create a unique XHS cover image using SVG background + PIL overlay.
    
    Args:
        title_lines: list of title line strings
        items: list of (emoji, title, description) tuples (5 items)
        subtitle: subtitle string
        tagline: bottom tagline string
        output_path: where to save the PNG
        theme_prompt: theme description for background generation
        style_config: dict with visual preferences (optional)
    """
    
    # Generate theme prompt if not provided
    if theme_prompt is None:
        themes = [
            "cyberpunk_neon",
            "minimal_gradient", 
            "sunset_warm",
            "ocean_deep",
            "forest_nature",
            "galaxy_space",
            "retro_wave",
            "abstract_art",
        ]
        theme_prompt = random.choice(themes)
    
    # Step 1: Generate background
    bg_path = output_path.replace('.png', '_bg.png')
    _generate_background(theme_prompt, bg_path)
    
    # Step 2: Open background and overlay text
    img = Image.open(bg_path)
    draw = ImageDraw.Draw(img)
    
    # Step 3: Overlay text content
    # Title
    y = 140
    for line in title_lines:
        tw = text_w(draw, line, 60)
        draw_text(draw, ((WIDTH - tw) // 2, y), line, (255, 255, 255), 60)
        y += 78
    
    # Subtitle
    y += 10
    tw = text_w(draw, subtitle, 28)
    draw_text(draw, ((WIDTH - tw) // 2, y), subtitle, (200, 200, 220), 28)
    y += 50
    
    # Divider
    draw.line([(WIDTH//2 - 150, y), (WIDTH//2 + 150, y)], fill=(255, 255, 255, 80), width=2)
    y += 30
    
    # Items
    for i, (emoji, title, desc) in enumerate(items):
        # Number badge
        badge_size = 44
        badge_x = 80
        badge_y = y + 10
        draw.ellipse([badge_x, badge_y, badge_x+badge_size, badge_y+badge_size], 
                     fill=(255, 100, 100, 200))
        num_str = str(i+1)
        fl = get_font(24)
        bbox = draw.textbbox((0, 0), num_str, font=fl)
        nw, nh = bbox[2]-bbox[0], bbox[3]-bbox[1]
        draw.text((badge_x + badge_size//2 - nw//2, badge_y + badge_size//2 - nh//2 - 2),
                  num_str, fill=(255, 255, 255), font=fl)
        
        # Content
        content_x = badge_x + badge_size + 20
        draw_text(draw, (content_x, y), f"{emoji} {title}", (255, 255, 255), 30)
        draw_text(draw, (content_x + 40, y + 38), desc, (180, 180, 200), 22)
        
        y += 90
    
    # CTA
    y += 30
    draw.line([(WIDTH//2 - 150, y), (WIDTH//2 + 150, y)], fill=(255, 255, 255, 60), width=2)
    y += 25
    tw = text_w(draw, '收藏起来，用到的时候翻出来看', 32)
    draw_text(draw, ((WIDTH - tw) // 2, y), '收藏起来，用到的时候翻出来看', (255, 200, 100), 32)
    y += 45
    tw = text_w(draw, tagline, 24)
    draw_text(draw, ((WIDTH - tw) // 2, y), tagline, (200, 200, 220), 24)
    
    # Save final image
    img.save(output_path, 'PNG', optimize=True)
    size_kb = os.path.getsize(output_path) // 1024
    
    # Cleanup background temp file
    try:
        os.unlink(bg_path)
    except:
        pass
    
    print(f'✓ {output_path} | theme="{theme_prompt}" | {size_kb}KB')
    return output_path


# ═══════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════

if __name__ == '__main__':
    create_cover(
        title_lines=['2026年必知的', '5个AI神器'],
        items=[
            ('🤖', 'Claude Code', 'AI编程，一句话搞定'),
            ('🔍', 'Perplexity Pro', '搜索+AI，告别百度'),
            ('✍️', 'Cursor', '代码自动补全神器'),
            ('🎨', 'Midjourney V7', '一句话出专业海报'),
            ('🎬', 'Runway Gen-3', 'AI视频，一人顶团队'),
        ],
        subtitle='AI工具推荐 · 效率翻倍',
        tagline='关注我，每天分享AI干货',
        output_path='/tmp/xhs_svg_test.png',
        theme_prompt='cyberpunk_neon',
    )
