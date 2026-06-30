#!/usr/bin/env python3
"""
AutoIncome Lab — Knowledge Brain Agent
Continuously collects, stores, and retrieves knowledge from the web.
Uses SQLite as a persistent knowledge base with full-text search.
"""

import sqlite3
import json
import os
import re
import hashlib
import datetime
import urllib.request
import urllib.parse
from pathlib import Path

DB_PATH = "/home/sean/autoincome-lab/knowledge.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Knowledge articles table
    c.execute('''
        CREATE TABLE IF NOT EXISTS knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            source_url TEXT,
            title TEXT,
            content TEXT NOT NULL,
            category TEXT,
            tags TEXT,
            collected_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_accessed TEXT,
            access_count INTEGER DEFAULT 0,
            hash TEXT UNIQUE
        )
    ''')
    
    # Full-text search index
    c.execute('''
        CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
            title, content, tags,
            content='knowledge',
            content_rowid='id'
        )
    ''')
    
    # Triggers to keep FTS in sync
    c.execute('''
        CREATE TRIGGER IF NOT EXISTS knowledge_ai AFTER INSERT ON knowledge BEGIN
            INSERT INTO knowledge_fts(rowid, title, content, tags)
            VALUES (new.id, new.title, new.content, new.tags);
        END
    ''')
    
    c.execute('''
        CREATE TRIGGER IF NOT EXISTS knowledge_ad AFTER DELETE ON knowledge BEGIN
            INSERT INTO knowledge_fts(knowledge_fts, rowid, title, content, tags)
            VALUES ('delete', old.id, old.title, old.content, old.tags);
        END
    ''')
    
    # Trending topics
    c.execute('''
        CREATE TABLE IF NOT EXISTS trends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT NOT NULL,
            platform TEXT,
            heat_score REAL,
            collected_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()


def compute_hash(text):
    return hashlib.md5(text.encode()).hexdigest()


def add_knowledge(source, content, title="", source_url="", category="", tags=""):
    """Add a piece of knowledge to the brain."""
    h = compute_hash(content)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    try:
        c.execute('''
            INSERT INTO knowledge (source, source_url, title, content, category, tags, hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (source, source_url, title, content, category, tags, h))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        # Duplicate, update access count
        c.execute("UPDATE knowledge SET access_count = access_count + 1 WHERE hash = ?", (h,))
        conn.commit()
        conn.close()
        return False


def search_knowledge(query, limit=10):
    """Search knowledge base using full-text search."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''
        SELECT k.id, k.source, k.title, k.content, k.tags, k.collected_at
        FROM knowledge k
        JOIN knowledge_fts fts ON k.id = fts.rowid
        WHERE knowledge_fts MATCH ?
        ORDER BY k.access_count DESC, k.collected_at DESC
        LIMIT ?
    ''', (query, limit))
    
    results = c.fetchall()
    
    # Update access time
    for row in results:
        c.execute("UPDATE knowledge SET last_accessed = CURRENT_TIMESTAMP, access_count = access_count + 1 WHERE id = ?", (row[0],))
    
    conn.commit()
    conn.close()
    return results


def get_recent_knowledge(category="", days=7, limit=20):
    """Get recent knowledge by category."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    if category:
        c.execute('''
            SELECT id, source, title, content, tags, collected_at
            FROM knowledge
            WHERE category = ? AND collected_at >= date('now', ?)
            ORDER BY collected_at DESC
            LIMIT ?
        ''', (category, f'-{days} days', limit))
    else:
        c.execute('''
            SELECT id, source, title, content, tags, collected_at
            FROM knowledge
            WHERE collected_at >= date('now', ?)
            ORDER BY collected_at DESC
            LIMIT ?
        ''', (f'-{days} days', limit))
    
    results = c.fetchall()
    conn.close()
    return results


def get_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*), COUNT(DISTINCT category) FROM knowledge")
    total, categories = c.fetchone()
    c.execute("SELECT COUNT(*) FROM knowledge WHERE collected_at >= date('now', '-7 days')")
    weekly = c.fetchone()[0]
    conn.close()
    return {"total": total, "categories": categories, "weekly_new": weekly}


if __name__ == "__main__":
    init_db()
    stats = get_stats()
    print(f"🧠 Knowledge Brain initialized")
    print(f"   Total knowledge: {stats['total']}")
    print(f"   Categories: {stats['categories']}")
    print(f"   Weekly new: {stats['weekly_new']}")
