#!/usr/bin/env python3
"""
Nuclei Scanner with Proxy Rotation — scans targets through rotating proxy pool.
Usage: python3 nuclei_rotator.py -f targets.txt [--tags xss,sqli] [--severity medium,high,critical]
"""

import json, sys, os, subprocess, random, time, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

POOL_FILE = "/home/sean/proxy-rotator/pool.json"
NUCLEI_BIN = os.path.expanduser("~/go/bin/nuclei")
TEMPLATES_DIR = "/home/sean/bbtools/nuclei-focus"  # Use focused 977-template set for Pi
RESULTS_DIR = "/home/sean/bbtools/scan_results"

Path(RESULTS_DIR).mkdir(exist_ok=True)

def load_proxies():
    """Load proxy pool, return list of proxy strings."""
    try:
        with open(POOL_FILE) as f:
            data = json.load(f)
        return [p["addr"] for p in data.get("proxies", [])]
    except:
        return []

def scan_target(target, proxy, args, run_id):
    """Run nuclei against one target through a proxy."""
    cmd = [
        NUCLEI_BIN,
        "-u", target,
        "-proxy", f"http://{proxy}",
        "-t", TEMPLATES_DIR,
        "-timeout", "10",
        "-retries", "1",
        "-no-interactsh",
        "-silent",
        "-stats-interval", "0",
    ]
    if args.tags:
        cmd += ["-tags", args.tags]
    if args.severity:
        cmd += ["-severity", args.severity]
    if args.exclude_tags:
        cmd += ["-etags", args.exclude_tags]
    # v3.8.0: no -mms flag, removed

    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.stdout.strip():
            lines = []
            for line in r.stdout.strip().split("\n"):
                lines.append(f"[{target}] {line}")
            return "\n".join(lines)
    except subprocess.TimeoutExpired:
        return f"[{target}] TIMEOUT"
    except Exception as e:
        return f"[{target}] ERROR: {e}"
    return None


def main():
    ap = argparse.ArgumentParser(description="Nuclei scanner with proxy rotation")
    ap.add_argument("-f", "--file", required=True, help="Target file (one URL per line)")
    ap.add_argument("--tags", help="Template tags (comma-separated)", 
                    default="xss,sqli,ssrf,rce,lfi,exposure,misconfig,cve,takeover,default-login,panel,unauth,idor,ssti,xxe,open-redirect")
    ap.add_argument("--severity", default="medium,high,critical",
                    help="Minimum severity (default: medium,high,critical)")
    ap.add_argument("--exclude_tags", help="Tags to exclude")
    ap.add_argument("--threads", type=int, default=5, help="Concurrent threads")
    ap.add_argument("--max-matched", type=int, default=1)
    ap.add_argument("--max-targets", type=int, default=0, help="Limit targets (0=all)")
    args = ap.parse_args()

    with open(args.file) as f:
        targets = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    
    if args.max_targets > 0:
        targets = targets[:args.max_targets]

    proxies = load_proxies()
    if not proxies:
        print("[!] No proxies in pool! Run proxy_pool.py --refresh first.")
        sys.exit(1)

    print(f"[*] Targets: {len(targets)}")
    print(f"[*] Proxies: {len(proxies)}")
    print(f"[*] Tags: {args.tags}")
    print(f"[*] Severity: {args.severity}")
    print(f"[*] Threads: {args.threads}")
    print()

    run_id = int(time.time())
    all_findings = []
    successful = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        futures = {}
        for target in targets:
            proxy = random.choice(proxies)
            futures[ex.submit(scan_target, target, proxy, args, run_id)] = target

        for f in as_completed(futures):
            target = futures[f]
            try:
                result = f.result(timeout=130)
                if result:
                    all_findings.append(result)
                    successful += 1
                    for line in result.split("\n"):
                        if line.strip():
                            print(f"  🔴 {line}")
                else:
                    failed += 1
            except Exception as e:
                failed += 1
                print(f"  ⚠️ {target}: {e}")

    outfile = f"{RESULTS_DIR}/nuclei_{run_id}.txt"
    with open(outfile, "w") as f:
        f.write(f"# Nuclei scan — {time.ctime()}\n")
        f.write(f"# Targets: {len(targets)}, Findings: {len(all_findings)}\n")
        f.write(f"# Tags: {args.tags}, Severity: {args.severity}\n\n")
        for finding in all_findings:
            f.write(finding + "\n")

    print(f"\n[+] Done! {successful} scanned, {len(all_findings)} findings → {outfile}")

if __name__ == "__main__":
    main()