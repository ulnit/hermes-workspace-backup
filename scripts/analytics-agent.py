#!/usr/bin/env python3
"""
AutoIncome Lab — Analytics Agent
Collect and track metrics across all channels.
Stores data in SQLite for trend analysis.
"""

import sqlite3
import json
import subprocess
import datetime
import os

DB_PATH = "/home/sean/autoincome-lab/analytics.db"
XHS_BIN = "/home/sean/.local/share/xhs-cli-venv/bin/xhs"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS xhs_metrics (
            date TEXT PRIMARY KEY,
            total_notes INTEGER,
            total_likes INTEGER,
            total_collects INTEGER,
            total_views INTEGER,
            total_comments INTEGER,
            daily_likes INTEGER,
            daily_collects INTEGER,
            daily_views INTEGER,
            daily_comments INTEGER
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS income (
            date TEXT PRIMARY KEY,
            lemonsqueezy REAL,
            other REAL,
            total REAL
        )
    ''')
    conn.commit()
    conn.close()


def get_xhs_data():
    try:
        result = subprocess.run(
            [XHS_BIN, "my-notes", "--json"],
            capture_output=True, text=True, timeout=30
        )
        data = json.loads(result.stdout)
        notes = data.get("data", {}).get("notes", [])
        return {
            "total_notes": len(notes),
            "total_likes": sum(n.get("likes", 0) for n in notes),
            "total_collects": sum(n.get("collected_count", 0) for n in notes),
            "total_views": sum(n.get("view_count", 0) for n in notes),
            "total_comments": sum(n.get("comments_count", 0) for n in notes),
        }
    except Exception as e:
        return {"error": str(e)}


def record_metrics():
    init_db()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    xhs = get_xhs_data()
    
    if "error" in xhs:
        print(f"Error fetching XHS data: {xhs['error']}")
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get yesterday's totals for delta calculation
    c.execute("SELECT total_likes, total_collects, total_views, total_comments FROM xhs_metrics ORDER BY date DESC LIMIT 1")
    yesterday = c.fetchone()
    
    if yesterday:
        daily_likes = xhs["total_likes"] - yesterday[0]
        daily_collects = xhs["total_collects"] - yesterday[1]
        daily_views = xhs["total_views"] - yesterday[2]
        daily_comments = xhs["total_comments"] - yesterday[3]
    else:
        daily_likes = daily_collects = daily_views = daily_comments = 0
    
    c.execute('''
        INSERT OR REPLACE INTO xhs_metrics 
        (date, total_notes, total_likes, total_collects, total_views, total_comments,
         daily_likes, daily_collects, daily_views, daily_comments)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (today, xhs["total_notes"], xhs["total_likes"], xhs["total_collects"],
          xhs["total_views"], xhs["total_comments"], daily_likes, daily_collects,
          daily_views, daily_comments))
    
    conn.commit()
    
    # Print summary
    c.execute("SELECT * FROM xhs_metrics ORDER BY date DESC LIMIT 7")
    rows = c.fetchall()
    conn.close()
    
    print(f"\n📊 Analytics — {today}")
    print(f"   Notes: {xhs['total_notes']} | Likes: {xhs['total_likes']} | Collects: {xhs['total_collects']}")
    print(f"   Views: {xhs['total_views']} | Comments: {xhs['total_comments']}")
    print(f"   Daily: +{daily_likes}👍 +{daily_collects}⭐ +{daily_views}👁 +{daily_comments}💬")


if __name__ == "__main__":
    record_metrics()
