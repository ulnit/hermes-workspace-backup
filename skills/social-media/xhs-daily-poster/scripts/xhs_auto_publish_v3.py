#!/usr/bin/env python3
"""
XHS Auto Publisher v3 — LLM驱动内容生成

流程：
  1. 脚本生成内容提示（话题+风格）
  2. 调用LLM生成完整文章
  3. 保存为草稿文件
  4. 由调用者（cron agent）做双模型审核
  5. 审核通过后调用发布

Usage:
    # 生成内容（不发布）
    python3 xhs_auto_publish_v3.py --generate-only
    
    # 从草稿文件发布
    python3 xhs_auto_publish_v3.py --publish-from-file /path/to/draft.json
"""

import subprocess
import json
import random
import os
import sys
import argparse
from datetime import datetime

# ── Configuration ─────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DRAFT_DIR = os.path.expanduser("~/.hermes/xhs_drafts")
os.makedirs(DRAFT_DIR, exist_ok=True)

HISTORY_PATH = os.path.expanduser("~/.hermes/xhs_publish_history.json")

# ── Trending Topics ────────────────────────────────────────
TRENDING_TOPICS = [
    {
        "id": "ai_agent",
        "topic": "AI Agent",
        "angle": "AI正在从'聊天工具'进化成'数字打工人'",
        "pain_point": "每天被重复性工作淹没",
        "keywords": ["Claude Computer Use", "OpenAI Operator", "AutoGPT", "Devin", "Multi-Agent"],
        "items": [
            ("🤖", "Claude Computer Use", "AI操控电脑帮你干活"),
            ("🧭", "OpenAI Operator", "浏览器自动填表下单"),
            ("🔁", "AutoGPT", "开源自主Agent框架"),
            ("💻", "Devin", "AI工程师独立写代码"),
            ("🧩", "Multi-Agent", "多智能体分工协作"),
        ],
    },
    {
        "id": "ai_coding",
        "topic": "AI编程",
        "angle": "不会写代码的人，正在用AI做出产品",
        "pain_point": "想学编程但门槛太高，或者写代码太慢",
        "keywords": ["Cursor", "Windsurf", "GitHub Copilot", "Bolt.new", "v0.dev"],
        "items": [
            ("⚡", "Cursor", "自然语言写应用"),
            ("🏄", "Windsurf", "理解整个项目的AI编程"),
            ("🤝", "GitHub Copilot", "代码补全集成IDE"),
            ("🚀", "Bolt.new", "浏览器秒出全栈应用"),
            ("🎛️", "v0.dev", "自然语言生成前端界面"),
        ],
    },
    {
        "id": "ai_video",
        "topic": "AI视频",
        "angle": "一个人就是一支视频团队",
        "pain_point": "做视频太耗时、成本太高",
        "keywords": ["Sora", "Runway Gen-3", "Pika 2.0", "HeyGen", "剪映AI"],
        "items": [
            ("🎬", "Sora", "文字直出电影级视频"),
            ("🏃", "Runway Gen-3", "图生视频丝滑转场"),
            ("✨", "Pika 2.0", "特效玩法简单上手"),
            ("🗣️", "HeyGen", "数字人口播多语言"),
            ("✂️", "剪映AI", "智能剪辑一键成片"),
        ],
    },
    {
        "id": "ai_research",
        "topic": "AI研究",
        "angle": "AI正在替代'搜索+阅读+整理'的繁琐流程",
        "pain_point": "信息过载，找不到重点",
        "keywords": ["Perplexity Pro", "Gemini Deep Research", "Grok", "Consensus", "Elicit"],
        "items": [
            ("🔍", "Perplexity Pro", "AI搜索带引用来源"),
            ("🧪", "Gemini研究", "深度报告自动汇总"),
            ("💬", "Grok", "实时信息快速问答"),
            ("📚", "Consensus", "论文级问答有依据"),
            ("📝", "Elicit", "文献综述自动提取"),
        ],
    },
    {
        "id": "ai_automation",
        "topic": "AI自动化",
        "angle": "搭建自动化工作流，让AI替你打工",
        "pain_point": "重复性工作占用大量时间",
        "keywords": ["n8n", "Make", "Zapier", "Relevance AI", "Langflow"],
        "items": [
            ("🔗", "n8n", "开源工作流可私有部署"),
            ("⚙️", "Make", "可视化编排百款应用"),
            ("⚡", "Zapier", "无代码自动化模板多"),
            ("🧠", "Relevance AI", "AI工作流业务场景"),
            ("🌊", "Langflow", "拖拽搭建LLM流程"),
        ],
    },
    {
        "id": "ai_design",
        "topic": "AI设计",
        "angle": "不会设计的人，正在用AI做出专业作品",
        "pain_point": "设计门槛高，外包成本高",
        "keywords": ["Midjourney V7", "Canva AI", "Figma AI", "Remove.bg", "Leonardo.ai"],
        "items": [
            ("🎨", "Midjourney V7", "文字生成海报级图片"),
            ("🖌️", "Canva AI", "模板+AI生成即开即用"),
            ("🧰", "Figma AI", "AI辅助UI智能布局"),
            ("✂️", "Remove.bg", "一键抠图边缘精准"),
            ("🖼️", "Leonardo.ai", "游戏素材风格可控"),
        ],
    },
    {
        "id": "ai_service",
        "topic": "AI接单",
        "angle": "用AI技能接单变现，副业月入过万",
        "pain_point": "想搞副业但不知道做什么，或者没有技能",
        "keywords": ["AI头像定制", "AI文案代写", "Python脚本", "AI设计接单", "自动化搭建"],
        "items": [
            ("🎨", "AI头像定制", "9.9元起，定制专属头像"),
            ("✍️", "AI文案代写", "小红书/公众号文案代写"),
            ("🐍", "Python脚本", "自动化脚本定制开发"),
            ("🖼️", "AI设计接单", "海报/logo/封面设计"),
            ("⚙️", "自动化搭建", "n8n/Zapier工作流搭建"),
        ],
    },
]

WRITING_STYLES = {
    "story": "故事型：用真实场景开头，引发共鸣。结构：场景引入 → 冲突/痛点 → 解决方案 → 结果展示 → 行动号召",
    "list": "清单型：数字+痛点，直接给出价值承诺。结构：痛点引入 → 数字预告 → 逐条展开 → 总结升华 → 互动引导",
    "comparison": "对比型：抛出争议性观点，引发好奇。结构：观点抛出 → 正反对比 → 数据支撑 → 结论建议 → 讨论引导",
    "tutorial": "教程型：承诺具体成果，降低行动门槛。结构：成果展示 → 步骤拆解 → 注意事项 → 常见问题 → 鼓励尝试",
    "opinion": "观点型：挑战常识，提出反直觉观点。结构：反常识观点 → 论据支撑 → 案例分析 → 深层原因 → 行动建议",
    "reverse": "反转型：先抑后扬，制造反差。结构：常见误区 → 真相揭示 → 正确做法 → 效果对比 → 总结",
}


def _load_history():
    """Load publish history, returning empty dict on error."""
    if not os.path.exists(HISTORY_PATH):
        return {"posts": [], "titles": [], "themes_used": [], "styles_used": []}
    try:
        with open(HISTORY_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"posts": [], "titles": [], "themes_used": [], "styles_used": []}


def _save_history(history):
    """Save publish history atomically."""
    tmp_path = HISTORY_PATH + ".tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, HISTORY_PATH)


def _record_post(title, topic_id, style, image_path):
    """Record a published post to history."""
    history = _load_history()
    history.setdefault("posts", [])
    history.setdefault("titles", [])
    history.setdefault("themes_used", [])
    history.setdefault("styles_used", [])

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    post = {
        "title": title,
        "topic": topic_id,
        "timestamp": timestamp,
        "style": style,
        "status": "published",
        "image": image_path,
    }
    history["posts"].append(post)
    history["titles"].append(title)
    if topic_id not in history["themes_used"]:
        history["themes_used"].append(topic_id)
    if style not in history["styles_used"]:
        history["styles_used"].append(style)

    _save_history(history)


def _get_recent_angles(history, n=5):
    """Return list of (topic_id, style) tuples for the last n posts."""
    posts = history.get("posts", [])
    recent = posts[-n:] if len(posts) >= n else posts
    return [(p.get("topic") or p.get("topic_id"), p.get("style")) for p in recent]


def _is_duplicate_angle(topic_id, style, history):
    """Check if this exact (topic, style) combo was used recently."""
    recent = _get_recent_angles(history, n=5)
    return (topic_id, style) in recent


def generate_prompt(topic, style_key):
    """Generate a prompt for LLM to create content."""

    style_desc = WRITING_STYLES[style_key]

    # 注入最近20篇标题，强制LLM避开重复角度和句式
    recent_titles = []
    try:
        hist = json.load(open(HISTORY_PATH, encoding='utf-8'))
        recent_titles = hist.get('titles', [])[-20:]
    except Exception:
        pass

    recent_block = ""
    if recent_titles:
        recent_block = "\n【最近已发布的标题——严禁重复其角度、句式、数字结构】\n" + \
            "\n".join(f"- {t}" for t in recent_titles) + "\n"

    prompt = f"""你是一个小红书内容创作专家。请根据以下要求创作一篇小红书笔记：

【话题】{topic['topic']}
【风格】{style_desc}
【核心观点】{topic['angle']}
【用户痛点】{topic['pain_point']}
【相关工具/关键词】{', '.join(topic['keywords'][:5])}
{recent_block}
要求：
1. 标题要吸引眼球，20字以内，适合小红书平台
2. 【反套路铁律】最近已发布的标题里如果存在"不会X？我用AI…""X款神器""打工人必看""月入过万"等句式，本次标题严禁使用这些句式。必须用一个全新的切入角度（个人真实经历、反常识观点、具体场景、对比测评、失败教训、数据实测等之一）
3. 正文要有干货、有温度，避免空洞的套话；开头第一句就要有具体场景或具体数字，禁止用"大家好""今天分享"开头
4. 内容要基于真实信息，不要编造；涉及数据/收入必须标注"个人经历，因人而异"
5. 结尾要有互动引导（提问或引导评论），但严禁使用诱导互动话术
6. 标签要相关（5-8个）
7. 总字数控制在300-500字
8. 【合规要求】严禁以下内容，否则会被平台处罚：
   - 诱导评论："评论区扣1""扣666""留言获取"等
   - 诱导关注："关注我发你""关注后私信"等
   - 诱导点赞："点赞过100更新"等
   - 诱导私信："私聊我""加我微信""加QQ"等
   - 诱导转发："转发后获取"等
   - 绝对化用语："最""第一""保证""绝对"等
   - 虚假宣传："包教包会""零风险""月入过万"等
   - 导流信息：微信号、QQ号、手机号、二维码等

   安全的互动引导示例：
   - ✅ "你觉得哪个工具最实用？"
   - ✅ "有遗漏的好工具欢迎补充~"
   - ✅ "收藏起来，用到的时候翻出来看"

   违规的互动引导示例：
   - ❌ "评论区扣1，我发你"
   - ❌ "关注我，私信发你"
   - ❌ "点赞过100，更新下一期"

请直接输出：
- 标题
- 正文（纯文本，不要加markdown格式）
- 标签（用#开头，空格分隔）
"""
    return prompt


def save_draft(title, body, tags, topic, style_key):
    """Save content as draft file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    draft = {
        "title": title,
        "body": body,
        "tags": tags,
        "topic_id": topic["id"],
        "topic_name": topic["topic"],
        "style": style_key,
        "timestamp": timestamp,
        "status": "pending_review",  # pending_review / approved / rejected
    }
    
    draft_path = os.path.join(DRAFT_DIR, f"draft_{timestamp}.json")
    with open(draft_path, 'w', encoding='utf-8') as f:
        json.dump(draft, f, ensure_ascii=False, indent=2)
    
    return draft_path


def load_draft(draft_path):
    """Load draft from file."""
    with open(draft_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_cover_image(title, topic, style_name, output_path):
    """Generate cover image — AI background (wan2.7-image-pro) with SVG fallback."""
    sys.path.insert(0, SCRIPT_DIR)
    import importlib.util

    # Create items based on topic keywords with unique descriptions
    items = []
    if "items" in topic and topic["items"]:
        for item in topic["items"][:5]:
            if isinstance(item, (list, tuple)) and len(item) >= 3:
                # item is (emoji, name, desc) tuple
                emoji, name, desc = item[0], item[1], item[2]
                items.append((emoji, name, desc[:25] if len(desc) > 25 else desc))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                name = item[0]
                desc = item[1] if len(item) > 1 else ""
                items.append(("🔥", name, desc[:20] + "..." if len(desc) > 20 else desc))
            else:
                items.append(("🔥", str(item), topic["angle"][:15] + "..."))
    else:
        for kw in topic["keywords"][:5]:
            items.append(("🔥", kw, topic["angle"][:15] + "..."))

    while len(items) < 5:
        items.append(("💡", "效率提升", "打工人必备"))

    # AI-first: wan2.7-image-pro background + VL review + auto SVG fallback
    spec = importlib.util.spec_from_file_location("image_gen_ai", os.path.join(SCRIPT_DIR, "image-gen-ai.py"))
    ai_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ai_mod)

    result = ai_mod.create_cover_ai(
        title_lines=[title[:10], title[10:20] if len(title) > 10 else ""],
        items=items,
        subtitle=f"{topic['topic']} · {style_name}",
        tagline="私信我，获取定制服务报价" if topic.get("id") == "ai_service" else "关注我，每天分享AI干货",
        output_path=output_path,
        topic_id=topic.get("id"),
    )
    return result


def publish_to_xhs(title, body, image_path):
    """Publish to Xiaohongshu using xhs-cli."""
    xhs_bin = os.path.expanduser("~/.local/bin/xhs")
    
    cmd = [
        xhs_bin, "post",
        "--title", title,
        "--body", body,
        "--images", image_path,
        "--topic", "AI工具",
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0, result.stdout + result.stderr


def main():
    parser = argparse.ArgumentParser(description="XHS Auto Publisher v3")
    parser.add_argument("--generate-only", action="store_true", help="Generate content but don't publish")
    parser.add_argument("--publish-from-file", help="Publish from a draft JSON file")
    parser.add_argument("--topic", default=None, help="Topic ID (auto-select if not specified)")
    parser.add_argument("--style", default=None, choices=list(WRITING_STYLES.keys()), help="Writing style")
    args = parser.parse_args()
    
    if args.publish_from_file:
        # Publish from existing draft
        draft = load_draft(args.publish_from_file)
        
        # Generate image
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.expanduser("~/.hermes/xhs_posts")
        os.makedirs(output_dir, exist_ok=True)
        
        topic_id = draft.get("topic_id", "")
        topic = next((t for t in TRENDING_TOPICS if t["id"] == topic_id), None)
        if topic is None:
            # Fallback: build a minimal topic dict from draft fields
            topic = {
                "id": topic_id or "ai_research",
                "topic": draft.get("topic_name", draft.get("topic", "AI研究")),
                "angle": draft.get("angle", "AI正在改变工作方式"),
                "pain_point": draft.get("pain_point", "效率提升"),
                "keywords": draft.get("keywords", ["AI", "效率", "工具"]),
            }
        image_path = os.path.join(output_dir, f"cover_v3_{timestamp}.png")
        
        print(f"🎨 Generating cover image...")
        generate_cover_image(draft["title"], topic, draft["style"], image_path)
        print(f"   ✓ Saved: {image_path}")
        
        # Publish
        print(f"\n📤 Publishing to Xiaohongshu...")
        success, msg = publish_to_xhs(draft["title"], draft["body"], image_path)
        
        if success:
            print(f"   ✓ Published successfully!")
            # Update draft status
            draft["status"] = "published"
            with open(args.publish_from_file, 'w', encoding='utf-8') as f:
                json.dump(draft, f, ensure_ascii=False, indent=2)
            # Record in history
            _record_post(draft["title"], draft.get("topic_id", ""), draft.get("style", ""), image_path)
        else:
            print(f"   ✗ Publish failed: {msg}")
            return 1
        
        return 0
    
    # Generate content
    if args.topic:
        topic = next((t for t in TRENDING_TOPICS if t["id"] == args.topic), random.choice(TRENDING_TOPICS))
    else:
        topic = random.choice(TRENDING_TOPICS)
    
    if args.style:
        style_key = args.style
    else:
        style_key = random.choice(list(WRITING_STYLES.keys()))
    
    # Generate prompt for LLM
    prompt = generate_prompt(topic, style_key)
    
    print("=" * 60)
    print("📝 Content Generation Prompt")
    print("=" * 60)
    print(prompt)
    print("=" * 60)
    
    # Save prompt for LLM to use
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prompt_path = os.path.join(DRAFT_DIR, f"prompt_{timestamp}.txt")
    with open(prompt_path, 'w', encoding='utf-8') as f:
        f.write(prompt)
    
    print(f"\n📄 Prompt saved to: {prompt_path}")
    print("\n下一步：")
    print("1. 将 prompt 发送给 LLM 生成内容")
    print("2. LLM 返回后，保存为 draft JSON")
    print("3. 双模型审核通过后，运行: python3 xhs_auto_publish_v3.py --publish-from-file <draft.json>")
    
    if args.generate_only:
        return 0
    
    # If not generate-only, we need the content from LLM
    # This would be called by the cron agent after LLM generates content
    print("\n⚠️  请使用 --generate-only 生成提示，或 --publish-from-file 发布已审核的内容")
    return 1


if __name__ == "__main__":
    sys.exit(main())
