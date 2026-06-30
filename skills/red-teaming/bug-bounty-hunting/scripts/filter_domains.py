#!/usr/bin/env python3
"""Fast concurrent catch-all filter for subdomains.
Uses ThreadPoolExecutor for parallel probing. Filters out:
- Catch-all domains (same response for root and random path)
- Cloudflare-blocked domains (403 with CF challenge)
Usage: python3 filter_domains.py <live_subdomains.txt>
Output: real_DOMAIN.txt, catchall_DOMAIN.txt, cf_blocked_DOMAIN.txt, error_DOMAIN.txt
"""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

RANDOM_PATH = "/nuclei-probe-x7k3m9p2q.html"
TIMEOUT = 6

def probe(url):
    """Probe a single domain: (url, root_status, root_len, probe_status, probe_len, cf_blocked)"""
    try:
        r = subprocess.run(
            ["curl", "-sk", "--connect-timeout", "4", "--max-time", str(TIMEOUT),
             "-o", "/dev/null", "-w", "%{http_code} %{size_download}", url],
            capture_output=True, text=True, timeout=TIMEOUT+2
        )
        parts = r.stdout.strip().split()
        rs = int(parts[0]) if parts else 0
        rl = int(parts[1]) if len(parts) > 1 else 0

        r2 = subprocess.run(
            ["curl", "-sk", "--connect-timeout", "4", "--max-time", str(TIMEOUT),
             "-o", "/dev/null", "-w", "%{http_code} %{size_download}", url.rstrip("/") + RANDOM_PATH],
            capture_output=True, text=True, timeout=TIMEOUT+2
        )
        parts2 = r2.stdout.strip().split()
        ps = int(parts2[0]) if parts2 else 0
        pl = int(parts2[1]) if len(parts2) > 1 else 0

        cf = False
        if rs == 403:
            try:
                r3 = subprocess.run(
                    ["curl", "-sk", "--connect-timeout", "4", "--max-time", "6",
                     "-H", "User-Agent: Mozilla/5.0",
                     "-o", "/tmp/cf_probe.txt", "-w", "%{http_code}", url],
                    capture_output=True, text=True, timeout=8
                )
                body = open("/tmp/cf_probe.txt", errors="ignore").read().lower()
                cf = "cloudflare" in body or "attention required" in body
            except:
                pass

        return (url, rs, rl, ps, pl, cf)
    except:
        return (url, 0, 0, 0, 0, False)

def main():
    infile = sys.argv[1] if len(sys.argv) > 1 else "live.txt"

    with open(infile) as f:
        domains = [line.split()[0] for line in f if line.strip()]

    real, catch_all, cf_blocked, errors = [], [], [], []

    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = {ex.submit(probe, url): url for url in domains}
        for i, f in enumerate(as_completed(futures)):
            url, rs, rl, ps, pl, cf = f.result()
            if rs == 0:
                print(f"x[{i+1}/{len(domains)}] timeout {url}", flush=True)
                errors.append(url)
            elif cf:
                print(f"!CF[{i+1}/{len(domains)}] blocked {url}", flush=True)
                cf_blocked.append(url)
            elif rs == ps and abs(rl - pl) < 500 and pl < 2000 and rs in (200, 301):
                print(f"-catch[{i+1}/{len(domains)}] {url} ({rs},{rl}B)", flush=True)
                catch_all.append(url)
            else:
                print(f"+real[{i+1}/{len(domains)}] {url} ({rs},{rl}B)", flush=True)
                real.append(url)

    base = infile.rsplit(".", 1)[0] if "." in infile else infile
    for fname, lst in [(f"real_{base}.txt", real), (f"catchall_{base}.txt", catch_all),
                        (f"cf_blocked_{base}.txt", cf_blocked), (f"error_{base}.txt", errors)]:
        with open(fname, "w") as f:
            for item in lst: f.write(item + "\n")

    print(f"\nDone: Real={len(real)} Catch-all={len(catch_all)} CF={len(cf_blocked)} Error={len(errors)}")

if __name__ == "__main__":
    main()