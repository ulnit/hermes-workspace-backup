#!/usr/bin/env python3
"""
AutoIncome Lab — Income Tracker Agent
Track LemonSqueezy sales and project revenue.
Runs weekly on Sundays.
"""

import json
import sqlite3
import datetime
import os
import urllib.request

DB_PATH = "/home/sean/autoincome-lab/analytics.db"
LS_API_KEY = os.path.expanduser("~/.hermes/lemonsqueezy_api_key.txt")


def get_lemonsqueezy_key():
    try:
        with open(LS_API_KEY, "r") as f:
            return f.read().strip()
    except:
        return None


def get_sales():
    """Fetch LemonSqueezy sales data."""
    api_key = get_lemonsqueezy_key()
    if not api_key:
        return {"error": "No API key found"}
    
    try:
        req = urllib.request.Request(
            "https://api.lemonsqueezy.com/v1/orders",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/vnd.api+json",
            }
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
            orders = data.get("data", [])
            total_revenue = 0
            total_orders = len(orders)
            for order in orders:
                attrs = order.get("attributes", {})
                total_revenue += float(attrs.get("total_usd", 0) or 0)
            return {
                "total_orders": total_orders,
                "total_revenue": round(total_revenue, 2),
            }
    except Exception as e:
        return {"error": str(e)}


def record_income():
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    sales = get_sales()
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS income (
            date TEXT PRIMARY KEY,
            lemonsqueezy REAL,
            other REAL,
            total REAL
        )
    ''')
    
    ls_revenue = sales.get("total_revenue", 0) if "error" not in sales else 0
    c.execute('''
        INSERT OR REPLACE INTO income (date, lemonsqueezy, other, total)
        VALUES (?, ?, ?, ?)
    ''', (today, ls_revenue, 0, ls_revenue))
    
    conn.commit()
    
    # Get weekly total
    c.execute("SELECT SUM(total) FROM income WHERE date >= date('now', '-7 days')")
    weekly = c.fetchone()[0] or 0
    
    # Get monthly total
    c.execute("SELECT SUM(total) FROM income WHERE date >= date('now', '-30 days')")
    monthly = c.fetchone()[0] or 0
    
    conn.close()
    
    print(f"\n💰 Income Report — {today}")
    if "error" in sales:
        print(f"   LemonSqueezy: ERROR — {sales['error']}")
    else:
        print(f"   LemonSqueezy: ${sales['total_revenue']} ({sales['total_orders']} orders)")
    print(f"   Weekly:  ${weekly:.2f}")
    print(f"   Monthly: ${monthly:.2f}")


if __name__ == "__main__":
    record_income()
