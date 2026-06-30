#!/usr/bin/env python3
"""
Proxy Pool Rotator — fetch, validate, cache free proxies from multiple GitHub sources.
Usage: python3 proxy_pool.py [--refresh] [--test 100] [--get] [--export]
"""

import subprocess
import random
import json
import sys
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

POOL_FILE = os.path.join(os.path.dirname(__file__), "pool.json")
TEST_URL = "http://httpbin.org/ip"
TIMEOUT = 5
MAX_WORKERS = 20

SOURCES = {
    "speedx_http": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "speedx_socks4": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
    "speedx_socks5": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    "monosans_http": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "monosans_socks4": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
    "monosans_socks5": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "hookzof_socks5": "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
    "jetkai_http": "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt",
    "jetkai_https": "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-https.txt",
    "jetkai_socks4": "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks4.txt",
    "jetkai_socks5": "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks5.txt",
    "roosterkid_https": "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "roosterkid_socks4": "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS4_RAW.txt",
    "roosterkid_socks5": "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS5_RAW.txt",
    "proxyscrape": "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
}


def fetch_source(name, url):
    """Fetch proxy list from one source."""
    try:
        r = subprocess.run(
            ["curl", "-s", "--max-time", "10", url],
            capture_output=True, text=True, timeout=12
        )
        lines = [l.strip() for l in r.stdout.splitlines() if l.strip() and ":" in l]
        return name, lines
    except Exception:
        return name, []


def parse_proxy(line):
    """Parse ip:port into standard dict."""
    line = line.strip().replace("\r", "")
    parts = line.split(":")
    if len(parts) >= 2:
        ip = parts[0]
        try:
            port = int(parts[1])
            if 1 <= port <= 65535:
                return {"ip": ip, "port": port, "addr": f"{ip}:{port}"}
        except ValueError:
            pass
    return None


def test_proxy(proxy, protocol="http"):
    """Test if proxy is alive."""
    addr = proxy["addr"]
    try:
        r = subprocess.run(
            ["curl", "-s", "--max-time", str(TIMEOUT),
             "--proxy", f"{protocol}://{addr}", TEST_URL],
            capture_output=True, text=True, timeout=TIMEOUT + 2
        )
        if r.returncode == 0 and "origin" in r.stdout:
            proxy["alive"] = True
            proxy["proto"] = protocol
            try:
                data = json.loads(r.stdout)
                proxy["external_ip"] = data.get("origin", "").split(",")[0]
            except Exception:
                proxy["external_ip"] = "unknown"
            return proxy
    except Exception:
        pass
    proxy["alive"] = False
    return proxy


def fetch_all():
    """Fetch from all sources in parallel."""
    all_proxies = {}
    print(f"[*] Fetching {len(SOURCES)} sources...")
    
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(fetch_source, name, url): name for name, url in SOURCES.items()}
        for f in as_completed(futures):
            name, lines = f.result()
            parsed = []
            for line in lines:
                p = parse_proxy(line)
                if p:
                    parsed.append(p)
            all_proxies[name] = parsed
            print(f"  {name}: {len(parsed)} proxies")
    
    # Deduplicate
    seen = set()
    unique = []
    for source, proxies in all_proxies.items():
        for p in proxies:
            if p["addr"] not in seen:
                seen.add(p["addr"])
                p["source"] = source
                unique.append(p)
    
    print(f"[*] Total unique: {len(unique)}")
    return unique


def test_all(proxies, count=None):
    """Test proxy liveness."""
    if count:
        proxies = random.sample(proxies, min(count, len(proxies)))
    
    alive = []
    print(f"[*] Testing {len(proxies)} proxies (timeout={TIMEOUT}s)...")
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futures = {ex.submit(test_proxy, p): p for p in proxies}
        for i, f in enumerate(as_completed(futures)):
            result = f.result()
            if result["alive"]:
                alive.append(result)
            if (i + 1) % 50 == 0:
                print(f"  ... {i+1}/{len(proxies)} done, {len(alive)} alive")
    
    print(f"[*] Alive: {len(alive)}/{len(proxies)}")
    return alive


def save_pool(alive):
    """Save working proxies to pool file."""
    data = {
        "updated": time.time(),
        "count": len(alive),
        "proxies": [{
            "addr": p["addr"],
            "ip": p["ip"],
            "port": p["port"],
            "proto": p.get("proto", "http"),
            "source": p.get("source", "unknown"),
            "external_ip": p.get("external_ip", ""),
        } for p in alive]
    }
    with open(POOL_FILE, "w") as f:
        json.dump(data, f, indent=2)
    print(f"[*] Saved {len(alive)} proxies → {POOL_FILE}")


def load_pool():
    """Load cached proxy pool."""
    if os.path.exists(POOL_FILE):
        try:
            with open(POOL_FILE) as f:
                data = json.load(f)
            age = time.time() - data.get("updated", 0)
            print(f"[*] Loaded {data['count']} cached proxies (age: {age/3600:.1f}h)")
            return data["proxies"]
        except Exception:
            pass
    return []


def get_random_proxy(pool=None):
    """Get a random working proxy."""
    if pool is None:
        pool = load_pool()
    if not pool:
        return None
    return random.choice(pool)


def export_curl_config(pool, path=None):
    """Export proxy list as curl config."""
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "proxies.txt")
    with open(path, "w") as f:
        for p in pool:
            f.write(f"{p['addr']}\n")
    print(f"[*] Exported {len(pool)} proxies → {path}")
    return path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="Fetch fresh proxies")
    ap.add_argument("--test", type=int, default=100, help="Test N proxies")
    ap.add_argument("--get", action="store_true", help="Get one random proxy")
    ap.add_argument("--export", action="store_true", help="Export to proxies.txt")
    args = ap.parse_args()
    
    if args.refresh:
        proxies = fetch_all()
        alive = test_all(proxies, count=args.test)
        save_pool(alive)
        export_curl_config(alive)
    elif args.get:
        pool = load_pool()
        if pool:
            p = random.choice(pool)
            print(json.dumps(p))
        else:
            print("No proxies in pool. Run --refresh first.")
    elif args.export:
        pool = load_pool()
        export_curl_config(pool)
    else:
        pool = load_pool()
        if pool:
            print(f"Pool: {len(pool)} proxies")
            print("Sample:")
            for p in pool[:5]:
                print(f"  {p['addr']} ({p.get('proto','http')}) via {p.get('source','?')}")
        else:
            print("Pool empty. Run: python3 proxy_pool.py --refresh")