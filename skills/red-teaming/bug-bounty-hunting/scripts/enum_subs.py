#!/usr/bin/env python3
"""Quick subdomain enum using accessible sources (OTX, URLScan, brute-force).
No Go binaries, no GitHub API, no blocked sources.
Usage: python3 enum_subs.py <domain>
Output: <domain>_subdomains.txt
"""
import subprocess, json, sys

TARGET = sys.argv[1] if len(sys.argv) > 1 else "example.com"
domains = set()

# Method 1: AlienVault OTX (usually accessible)
print("[*] AlienVault OTX...")
try:
    r = subprocess.run(
        ["curl", "-sk", "--connect-timeout", "10", "--max-time", "15",
         f"https://otx.alienvault.com/api/v1/indicators/domain/{TARGET}/passive_dns"],
        capture_output=True, text=True, timeout=20
    )
    data = json.loads(r.stdout)
    for entry in data.get("passive_dns", []):
        hostname = entry.get("hostname", "")
        if hostname.endswith(f".{TARGET}") or hostname == TARGET:
            domains.add(hostname.lower())
    print(f"  Found {len(domains)}")
except Exception as e:
    print(f"  Error: {e}")

# Method 2: URLScan.io
print("[*] URLScan.io...")
try:
    r = subprocess.run(
        ["curl", "-sk", "--connect-timeout", "10", "--max-time", "15",
         f"https://urlscan.io/api/v1/search/?q=domain:{TARGET}&size=100"],
        capture_output=True, text=True, timeout=20
    )
    data = json.loads(r.stdout)
    for result in data.get("results", []):
        page = result.get("page", {})
        hostname = page.get("domain", "")
        if hostname.endswith(f".{TARGET}") or hostname == TARGET:
            domains.add(hostname.lower())
    print(f"  Found {len(domains)}")
except Exception as e:
    print(f"  Error: {e}")

# Method 3: Common subdomain brute-force
print("[*] Brute-force common subdomains...")
COMMON = ["www", "mail", "api", "blog", "dev", "staging", "app", "admin",
          "cdn", "docs", "status", "support", "help", "developer", "login",
          "dashboard", "assets", "static", "media", "images", "img",
          "m", "mobile", "beta", "test", "shop", "store", "billing",
          "auth", "accounts", "community", "forum", "chat", "internal",
          "corp", "corporate", "partners", "affiliate", "careers", "jobs"]
count_before = len(domains)
for sub in COMMON:
    host = f"{sub}.{TARGET}"
    try:
        r = subprocess.run(
            ["curl", "-sk", "--connect-timeout", "3", "--max-time", "5",
             "-o", "/dev/null", "-w", "%{http_code}", f"https://{host}"],
            capture_output=True, text=True, timeout=6
        )
        code = r.stdout.strip()
        if code and code != "000":
            domains.add(host)
    except:
        pass
print(f"  Found {len(domains) - count_before} new (total: {len(domains)})")

# Save results
outfile = f"{TARGET.replace('.','_')}_subdomains.txt"
with open(outfile, "w") as f:
    for d in sorted(domains):
        f.write(f"https://{d}\n")

print(f"\n=== {len(domains)} subdomains === ")
for d in sorted(domains)[:20]:
    print(f"  https://{d}")
if len(domains) > 20:
    print(f"  ... and {len(domains)-20} more")
print(f"Saved to {outfile}")