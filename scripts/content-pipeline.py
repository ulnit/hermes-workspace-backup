#!/usr/bin/env python3
"""
AutoIncome Lab — Content Pipeline Orchestrator
Full pipeline: Collect → Store → Think → Create → Post
Runs before each XHS post to ensure fresh, informed content.
"""

import sys
import os
import subprocess
import datetime
import random

# Import modules directly
import importlib.util

def load_module_from_path(module_name, path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

web_scraper = load_module_from_path("web_scraper", "/home/sean/.hermes/scripts/web-scraper.py")
knowledge_brain = load_module_from_path("knowledge_brain", "/home/sean/.hermes/scripts/knowledge-brain.py")
content_creator = load_module_from_path("content_creator", "/home/sean/.hermes/scripts/content-creator.py")
image_gen_pro = load_module_from_path("image_gen_pro", "/home/sean/.hermes/skills/social-media/xhs-daily-poster/scripts/image-gen-pro.py")

collect_all = web_scraper.collect_all
search_knowledge = knowledge_brain.search_knowledge
get_stats = knowledge_brain.get_stats
create_post = content_creator.create_post
create_cover = image_gen_pro.create_cover

XHS_BIN = "/home/sean/.local/share/xhs-cli-venv/bin/xhs"

# Topic rotation
TOPICS = [
    "AI效率",
    "AI副业", 
    "AI工具",
    "AI编程",
    "AI设计",
    "AI写作",
]


def run_pipeline():
    """Run the full content creation pipeline."""
    
    print("=" * 60)
    print("🚀 AutoIncome Lab — Content Pipeline")
    print(f"   Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    
    # Step 1: Collect fresh knowledge
    print("\n📡 Step 1: Collecting fresh knowledge...")
    try:
        collected = collect_all()
        print(f"   ✅ Collected {len(collected)} new items")
    except Exception as e:
        print(f"   ⚠️ Collection error: {e}")
        collected = []
    
    # Step 2: Check knowledge stats
    print("\n🧠 Step 2: Checking knowledge brain...")
    try:
        stats = get_stats()
        print(f"   Total knowledge: {stats['total']}")
        print(f"   Weekly new: {stats['weekly_new']}")
    except Exception as e:
        print(f"   ⚠️ Stats error: {e}")
    
    # Step 3: Pick topic (rotate to avoid repetition)
    print("\n🎯 Step 3: Selecting topic...")
    topic = random.choice(TOPICS)
    print(f"   Selected: {topic}")
    
    # Step 4: Deep thinking - search knowledge for inspiration
    print(f"\n🤔 Step 4: Deep thinking on '{topic}'...")
    try:
        # Build bilingual search terms
        # Map Chinese topics to English equivalents
        topic_map = {
            "AI效率": ["AI efficiency", "productivity automation"],
            "AI副业": ["AI side hustle", "AI freelance"],
            "AI工具": ["AI tools", "AI software"],
            "AI编程": ["AI coding", "AI programming"],
            "AI设计": ["AI design", "AI graphic design"],
            "AI写作": ["AI writing", "AI content creation"],
        }
        
        # Combine topic with English translations
        search_terms = ["AI", "artificial intelligence", "machine learning"]
        if topic in topic_map:
            search_terms = topic_map[topic] + search_terms
        
        print(f"   Search terms: {search_terms}")
        
        knowledge = []
        for term in search_terms:
            results = search_knowledge(term, limit=3)
            knowledge.extend(results)
        
        # Deduplicate by ID
        seen = set()
        unique_knowledge = []
        for item in knowledge:
            if item[0] not in seen:
                seen.add(item[0])
                unique_knowledge.append(item)
        knowledge = unique_knowledge[:5]
        
        print(f"   Found {len(knowledge)} relevant knowledge items")
        for item in knowledge[:3]:
            title = item[2] if len(item) > 2 else "?"
            print(f"   • {title[:50]}...")
    except Exception as e:
        print(f"   ⚠️ Search error: {e}")
        knowledge = []
    
    # Step 5: Generate content
    print("\n✍️ Step 5: Generating content...")
    try:
        post = create_post(topic=topic)
        print(f"   Title: {post['title']}")
        print(f"   Knowledge sources: {post['knowledge_sources']}")
    except Exception as e:
        print(f"   ⚠️ Content error: {e}")
        post = None
    
    if not post:
        print("\n❌ Pipeline failed at content generation")
        return
    
    # Step 6: Generate image
    print("\n🎨 Step 6: Generating cover image...")
    try:
        image_path = "/home/sean/xhs_pipeline.png"
        
        # Map topic to image content
        topic_items = {
            "AI效率": [
                ("⚡", "AI写周报", "5分钟生成专业汇报"),
                ("📝", "AI会议纪要", "录音转文字+提炼重点"),
                ("📊", "AI处理表格", "一句话分析数据"),
                ("📚", "AI阅读助手", "长文档一键总结"),
                ("✉️", "AI邮件助手", "自动润色+翻译"),
            ],
            "AI副业": [
                ("🤖", "AI代写文案", "接单平台写文案"),
                ("🎨", "AI设计接单", "Canva AI做海报"),
                ("📹", "AI视频剪辑", "剪映AI自动剪辑"),
                ("📝", "AI翻译润色", "翻译论文简历"),
                ("💰", "AI数据标注", "手机就能做"),
            ],
            "AI工具": [
                ("🔧", "AI编程助手", "Cursor免费版"),
                ("🎨", "AI设计工具", "Canva AI"),
                ("📝", "AI写作神器", "Claude免费额度"),
                ("🎬", "AI视频剪辑", "剪映AI"),
                ("🤖", "AI自动化", "Make/n8n"),
            ],
        }
        
        items = topic_items.get(topic, topic_items["AI效率"])
        
        create_cover(
            title_lines=post['title'].split("，")[:2] if "，" in post['title'] else [post['title'][:10], ""],
            items=items,
            subtitle="基于最新资讯整理 🔥",
            tagline="关注我，每天分享AI干货 💡",
            output_path=image_path,
            theme_name=None,  # random
        )
        print(f"   ✅ Image: {image_path}")
    except Exception as e:
        print(f"   ⚠️ Image error: {e}")
        image_path = None
    
    # Step 7: Post to XHS
    print("\n📤 Step 7: Posting to Xiaohongshu...")
    try:
        cmd = [
            XHS_BIN, "post",
            "--title", post['title'],
            "--body", post['body'],
            "--topic", "AI工具",
            "--json"
        ]
        if image_path and os.path.exists(image_path):
            cmd.extend(["--images", image_path])
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if '"ok": true' in result.stdout:
            print("   ✅ Posted successfully!")
            # Extract note ID
            import json
            try:
                data = json.loads(result.stdout.split("\n")[-2] if len(result.stdout.split("\n")) > 1 else result.stdout)
                note_id = data.get("data", {}).get("id", "?")
                print(f"   Note ID: {note_id}")
            except:
                pass
        else:
            print(f"   ⚠️ Post error: {result.stdout[:200]}")
    except Exception as e:
        print(f"   ⚠️ Post error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ Pipeline complete!")
    print("=" * 60)


if __name__ == "__main__":
    run_pipeline()
