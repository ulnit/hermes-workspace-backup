#!/usr/bin/env python3
"""
AutoIncome Lab — Content Pipeline Orchestrator
Full pipeline: Collect → Store → Think → Create → Post
"""

import sys
import os
import subprocess
import datetime
import random
import importlib.util

# Load modules directly
spec = importlib.util.spec_from_file_location("web_scraper", "/home/sean/.hermes/scripts/web-scraper.py")
web_scraper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web_scraper)

collect_all = web_scraper.collect_all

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
    
    # Step 2: Pick topic (rotate to avoid repetition)
    print("\n🎯 Step 2: Selecting topic...")
    topic = random.choice(TOPICS)
    print(f"   Selected: {topic}")
    
    # Step 3: Generate content
    print("\n✍️ Step 3: Generating content...")
    # Import content creator
    spec2 = importlib.util.spec_from_file_location("content_creator", "/home/sean/.hermes/scripts/content-creator.py")
    cc = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(cc)
    
    post = cc.create_post(topic=topic)
    print(f"   Title: {post['title']}")
    
    # Step 4: Generate image
    print("\n🎨 Step 4: Generating cover image...")
    # Import image generator
    spec3 = importlib.util.spec_from_file_location("image_gen_pro", "/home/sean/.hermes/skills/social-media/xhs-daily-poster/scripts/image-gen-pro.py")
    ig = importlib.util.module_from_spec(spec3)
    spec3.loader.exec_module(ig)
    
    image_path = "/home/sean/xhs_pipeline.png"
    ig.create_cover(
        title_lines=post['title'].split(",")[:2],
        items=[("🤖", "Item 1", "Description 1"), ("📝", "Item 2", "Description 2"),
               ("📊", "Item 3", "Description 3"), ("📚", "Item 4", "Description 4"),
               ("✉️", "Item 5", "Description 5")],
        subtitle="基于最新资讯整理 🔥",
        tagline="关注我，每天分享AI干货 💡",
        output_path=image_path,
        theme_name=None,
    )
    print(f"   ✅ Image: {image_path}")
    
    # Step 5: Post to XHS
    print("\n📤 Step 5: Posting to Xiaohongshu...")
    try:
        cmd = [
            XHS_BIN, "post",
            "--title", post['title'],
            "--body", post['body'],
            "--topic", "AI工具",
            "--json"
        ]
        if os.path.exists(image_path):
            cmd.extend(["--images", image_path])
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if '"ok": true' in result.stdout:
            print("   ✅ Posted successfully!")
        else:
            print(f"   ⚠️ Post error: {result.stdout[:200]}")
    except Exception as e:
        print(f"   ⚠️ Post error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ Pipeline complete!")
    print("=" * 60)


if __name__ == "__main__":
    run_pipeline()
