#!/usr/bin/env python3
"""
AutoIncome Lab — CEO Agent
Daily review: collect data from all channels, generate report, adjust strategy.
Runs at 23:00 daily.
"""

import json
import subprocess
import datetime
import os
import sys

# Config
XHS_BIN = "/home/sean/.local/share/xhs-cli-venv/bin/xhs"
REPORT_DIR = "/home/sean/autoincome-lab/reports"
os.makedirs(REPORT_DIR, exist_ok=True)


def run(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        return result.stdout.strip()
    except Exception as e:
        return f"ERROR: {e}"


def get_xhs_stats():
    """Get recent XHS notes performance."""
    output = run(f"{XHS_BIN} my-notes --json")
    try:
        data = json.loads(output)
        notes = data.get("data", {}).get("notes", [])
        total_likes = sum(n.get("likes", 0) for n in notes)
        total_collects = sum(n.get("collected_count", 0) for n in notes)
        total_views = sum(n.get("view_count", 0) for n in notes)
        total_comments = sum(n.get("comments_count", 0) for n in notes)
        recent = notes[:5] if notes else []
        return {
            "total_notes": len(notes),
            "total_likes": total_likes,
            "total_collects": total_collects,
            "total_views": total_views,
            "total_comments": total_comments,
            "recent_notes": [
                {
                    "title": n.get("display_title", "?"),
                    "likes": n.get("likes", 0),
                    "collects": n.get("collected_count", 0),
                    "views": n.get("view_count", 0),
                    "comments": n.get("comments_count", 0),
                    "date": n.get("time", "?"),
                }
                for n in recent
            ]
        }
    except Exception as e:
        return {"error": str(e), "raw": output[:200]}


def generate_report():
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    
    xhs = get_xhs_stats()
    
    report = f"""
╔══════════════════════════════════════════════════════════════╗
║     🤖 AutoIncome Lab — CEO Daily Report ({today})       ║
╠══════════════════════════════════════════════════════════════╣

📱 小红书 (Xiaohongshu)
   ├─ 总笔记数: {xhs.get('total_notes', 0)}
   ├─ 总点赞:   {xhs.get('total_likes', 0)}
   ├─ 总收藏:   {xhs.get('total_collects', 0)}
   ├─ 总阅读:   {xhs.get('total_views', 0)}
   └─ 总评论:   {xhs.get('total_comments', 0)}

📊 最近5篇笔记:
"""
    for note in xhs.get("recent_notes", []):
        report += f"   • {note['title'][:40]}\n"
        report += f"     👍{note['likes']} ⭐{note['collects']} 👁{note['views']} 💬{note['comments']}\n"
    
    report += f"""
💰 收入追踪
   ├─ LemonSqueezy: $0.00 (待接入API)
   └─ 今日总计:   $0.00

📈 策略建议
   • 继续每日2篇小红书内容
   • 关注收藏率>10%的笔记，复制成功经验
   • 下周尝试AI副业方法主题（低竞争高收藏）

╚══════════════════════════════════════════════════════════════╝
"""
    
    # Save report
    report_path = f"{REPORT_DIR}/report_{today}.txt"
    with open(report_path, "w") as f:
        f.write(report)
    
    print(report)
    print(f"Report saved: {report_path}")
    return report


if __name__ == "__main__":
    generate_report()
