#!/usr/bin/env python3
"""subenum.py — Fast subdomain enumeration using crt.sh, AlienVault, and URLScan.
Zero dependencies — Python stdlib only."""

import sys, json, re
from urllib.request import urlopen, Request
from concurrent.futures import ThreadPoolExecutor, as_completed

UA = "Mozilla/5.0 (compatible; Hermes-BugBounty/1.0)"

def fetch_json(url):
    req = Request(url, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    except:
        return []

def crtsh(domain):
    """crt.sh certificate transparency logs"""
    subs = set()
    try:
        data = fetch_json(f"https://crt.sh/?q=%.{domain}&output=json")
        for entry in data:
            name = entry.get("name_value", "")
            for n in name.split("\n"):
                n = n.strip().lower().lstrip("*.")
                if n.endswith(f".{domain}") or n == domain:
                    subs.add(n)
    except:
        pass
    return subs

def alienvault(domain):
    """AlienVault OTX passive DNS"""
    subs = set()
    try:
        data = fetch_json(f"https://otx.alienvault.com/api/v1/indicators/domain/{domain}/passive_dns")
        for entry in data.get("passive_dns", []):
            h = entry.get("hostname", "").strip().lower()
            if h.endswith(f".{domain}") or h == domain:
                subs.add(h)
    except:
        pass
    return subs

def urlscan(domain):
    """urlscan.io search"""
    subs = set()
    try:
        data = fetch_json(f"https://urlscan.io/api/v1/search/?q=domain:{domain}&size=100")
        for r in data.get("results", []):
            page = r.get("page", {}).get("domain", "").strip().lower()
            if page.endswith(f".{domain}"):
                subs.add(page)
    except:
        pass
    return subs

def enumerate(domain):
    print(f"[*] Enumerating subdomains for: {domain}")
    all_subs = set()

    with ThreadPoolExecutor(max_workers=3) as ex:
        futures = {
            ex.submit(fn, domain): name
            for fn, name in [(crtsh, "crt.sh"), (alienvault, "AlienVault"), (urlscan, "urlscan.io")]
        }
        for f in as_completed(futures):
            name = futures[f]
            try:
                result = f.result(timeout=20)
                all_subs.update(result)
                print(f"  [{name}] found {len(result)} subdomains")
            except Exception as e:
                print(f"  [{name}] error: {e}")

    return sorted(all_subs)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 subenum.py <domain>")
        print("Example: python3 subenum.py example.com")
        sys.exit(1)

    domain = sys.argv[1].strip().lower()
    subs = enumerate(domain)
    
    output = f"subs_{domain}.txt"
    with open(output, "w") as f:
        for s in subs:
            f.write(s + "\n")
    
    print(f"\n[+] Found {len(subs)} subdomains for {domain}")
    print(f"[+] Saved to {output}")

    for s in subs[:20]:
        print(f"  {s}")
    if len(subs) > 20:
        print(f"  ... and {len(subs)-20} more")