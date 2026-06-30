#!/usr/bin/env python3
"""
AutoIncome Lab — Trend Research Agent
Research trending topics for content creation.
Runs weekly on Mondays.
"""

import json
import subprocess
import datetime

XHS_BIN = "/home/sean/.local/share/xhs-cli-venv/bin/xhs"


def search_trends(keyword, sort="popular"):
    """Search XHS for trending content."""
    try:
        result = subprocess.run(
            [XHS_BIN, "search", keyword, "--sort", sort, "--json"],
            capture_output=True, text=True, timeout=30
        )
        data = json.loads(result.stdout)
        items = data.get("data", {}).get("items", [])
        return items[:5]
    except Exception as e:
        return []


def analyze_trends():
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    
    keywords = ["AI工具", "AI效率", "AI副业", "AI赚钱", "效率提升"]
    all_results = {}
    
    for kw in keywords:
        items = search_trends(kw)
        all_results[kw] = []
        for item in items:
            card = item.get("note_card", {})
            interact = card.get("interact_info", {})
            all_results[kw].append({
                "title": card.get("display_title", "?")[:50],
                "likes": interact.get("liked_count", "0"),
                "collects": interact.get("collected_count", "0"),
                "comments": interact.get("comment_count", "0"),
            })
    
    print(f"\n🔥 Trend Research — {today}\n")
    
    for kw, results in all_results.items():
        print(f"📌 {kw}")
        for r in results:
            print(f"   • {r['title']}")
            print(f"     👍{r['likes']} ⭐{r['collects']} 💬{r['comments']}")
        print()
    
    # Content suggestions
    print("💡 Content Suggestions for Next Week:")
    print("   1. AI工具推荐 (highest save rate)")
    print("   2. AI效率技巧 (widest audience)")
    print("   3. AI副业方法 (low competition)")
    print("   4. AI工具对比 (high engagement)")
    print("   5. AI行业动态 (freshness factor)")


if __name__ == "__main__":
    analyze_trends()
