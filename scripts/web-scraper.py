#!/usr/bin/env python3
"""
AutoIncome Lab — Web Scraper Agent
Collects latest news, trends, and information from the web.
Runs before each content creation session.
"""

import json
import urllib.request
import urllib.parse
import re
import sys
import os
import datetime

sys.path.insert(0, '/home/sean/.hermes/scripts')
from knowledge_brain import add_knowledge, init_db

# Sources to scrape
SOURCES = {
    "hackernews": "https://hn.algolia.com/api/v1/search_by_date?query=AI&tags=story&hitsPerPage=10",
    "producthunt": "https://www.producthunt.com/feed?category=ai",
    "github_trending": "https://github.com/trending?since=daily",
    "reddit_ai": "https://www.reddit.com/r/artificial/search.json?q=AI+tools&sort=new&limit=10",
    "arxiv": "http://export.arxiv.org/api/query?search_query=all:AI+tools&start=0&max_results=10&sortBy=submittedDate&sortOrder=descending",
}


def fetch_hackernews():
    """Fetch latest AI stories from HackerNews."""
    try:
        req = urllib.request.Request(
            SOURCES["hackernews"],
            headers={"User-Agent": "AutoIncome-Lab/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            hits = data.get("hits", [])
            results = []
            for hit in hits[:5]:
                results.append({
                    "title": hit.get("title", ""),
                    "url": hit.get("url", ""),
                    "points": hit.get("points", 0),
                    "source": "HackerNews"
                })
            return results
    except Exception as e:
        print(f"HackerNews fetch error: {e}")
        return []


def fetch_reddit():
    """Fetch latest from r/artificial."""
    try:
        req = urllib.request.Request(
            SOURCES["reddit_ai"],
            headers={"User-Agent": "AutoIncome-Lab/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            posts = data.get("data", {}).get("children", [])
            results = []
            for post in posts[:5]:
                p = post.get("data", {})
                results.append({
                    "title": p.get("title", ""),
                    "url": f"https://reddit.com{p.get('permalink', '')}",
                    "score": p.get("score", 0),
                    "source": "Reddit r/artificial"
                })
            return results
    except Exception as e:
        print(f"Reddit fetch error: {e}")
        return []


def fetch_arxiv():
    """Fetch latest AI papers from arXiv."""
    try:
        req = urllib.request.Request(
            SOURCES["arxiv"],
            headers={"User-Agent": "AutoIncome-Lab/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode()
            # Parse XML-like response
            titles = re.findall(r'<title>([^<]+)</title>', content)[1:6]  # Skip first (query title)
            urls = re.findall(r'<id>([^<]+)</id>', content)[1:6]
            results = []
            for title, url in zip(titles, urls):
                results.append({
                    "title": title.strip(),
                    "url": url.strip(),
                    "source": "arXiv"
                })
            return results
    except Exception as e:
        print(f"arXiv fetch error: {e}")
        return []


def collect_all():
    """Collect from all sources and store in knowledge brain."""
    init_db()
    
    print(f"🔍 Collecting knowledge... ({datetime.datetime.now().strftime('%Y-%m-%d %H:%M')})")
    
    all_items = []
    
    # HackerNews
    hn = fetch_hackernews()
    for item in hn:
        all_items.append(item)
        add_knowledge(
            source="HackerNews",
            content=item["title"],
            title=item["title"],
            source_url=item["url"],
            category="AI_News",
            tags="AI,tools,news"
        )
    print(f"   HackerNews: {len(hn)} items")
    
    # Reddit
    reddit = fetch_reddit()
    for item in reddit:
        all_items.append(item)
        add_knowledge(
            source="Reddit",
            content=item["title"],
            title=item["title"],
            source_url=item["url"],
            category="AI_Discussion",
            tags="AI,discussion,trends"
        )
    print(f"   Reddit: {len(reddit)} items")
    
    # arXiv
    arxiv = fetch_arxiv()
    for item in arxiv:
        all_items.append(item)
        add_knowledge(
            source="arXiv",
            content=item["title"],
            title=item["title"],
            source_url=item["url"],
            category="AI_Research",
            tags="AI,research,paper"
        )
    print(f"   arXiv: {len(arxiv)} items")
    
    print(f"\n✅ Total collected: {len(all_items)} items")
    return all_items


if __name__ == "__main__":
    collect_all()
