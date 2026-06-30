#!/usr/bin/env python3
"""vulnscan.py — Lightweight vulnerability scanner.
Checks: XSS, open redirects, exposed files, missing security headers.
Zero dependencies — Python stdlib only."""

import sys, re, ssl
from urllib.request import urlopen, Request
from urllib.parse import urljoin, urlparse, quote
from concurrent.futures import ThreadPoolExecutor, as_completed

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

UA = "Mozilla/5.0 (compatible; Hermes-BB/1.0)"

def fetch(url, timeout=8):
    try:
        req = Request(url, headers={"User-Agent": UA})
        with urlopen(req, timeout=timeout, context=ctx) as r:
            return r.read().decode(errors="replace"), r.status, dict(r.headers)
    except:
        return "", 0, {}

def check_xss(url, param):
    payload = quote("<script>alert('XSS')</script>")
    test_url = f"{url}?{param}={payload}"
    body, _, _ = fetch(test_url)
    if "<script>alert('XSS')</script>" in body:
        return f"[XSS] Reflected in param '{param}' — {test_url}"
    return None

def check_open_redirect(url, param):
    payload = quote("https://evil.com")
    test_url = f"{url}?{param}={payload}"
    try:
        req = Request(test_url, headers={"User-Agent": UA})
        with urlopen(req, timeout=8, context=ctx) as r:
            if "evil.com" in r.geturl():
                return f"[OpenRedirect] '{param}' redirects to arbitrary URL — {test_url}"
    except:
        pass
    return None

def check_exposed(url):
    paths = [
        "/.git/config", "/.env", "/.env.backup", "/.env.local",
        "/wp-config.php", "/config.php", "/config.yml",
        "/backup.zip", "/dump.sql",
        "/phpinfo.php", "/server-status",
        "/.DS_Store", "/robots.txt", "/sitemap.xml",
        "/admin", "/wp-admin", "/login", "/api/docs", "/swagger",
        "/graphql", "/actuator/health",
    ]
    findings = []
    for path in paths:
        try:
            test_url = urljoin(url, path)
            req = Request(test_url, headers={"User-Agent": UA})
            with urlopen(req, timeout=5, context=ctx) as r:
                body = r.read(1024).decode(errors="replace")
                f = f"[Exposed] {test_url} [{r.status}]"
                if "/.git/" in path and "refs" in body:
                    f += " — Git repo exposed!"
                elif "/.env" in path and ("DB_" in body or "API_KEY" in body or "SECRET" in body):
                    f += " — Credentials exposed!"
                elif "phpinfo" in path:
                    f += " — PHP info exposed!"
                findings.append(f)
        except:
            pass
    return findings

def check_headers(url):
    findings = []
    try:
        _, _, headers = fetch(url)
        required = {
            "X-Frame-Options": "Missing clickjacking protection",
            "Content-Security-Policy": "Missing CSP",
            "Strict-Transport-Security": "Missing HSTS",
        }
        for hdr, desc in required.items():
            if hdr not in headers:
                findings.append(f"[Header] {url} — {desc}")
    except:
        pass
    return findings

def quick_scan(url):
    results = []
    print(f"  Scanning: {url}")
    results.extend(check_exposed(url))
    results.extend(check_headers(url))
    for p in ["q", "search", "s", "id", "page", "redirect", "url", "next", "return", "goto", "ref"]:
        if x := check_xss(url, p):
            results.append(x); print(f"    {x}")
        if r := check_open_redirect(url, p):
            results.append(r); print(f"    {r}")
    return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 vulnscan.py <url>  OR  python3 vulnscan.py -f <urls.txt>")
        sys.exit(1)

    urls = [sys.argv[1]]
    if sys.argv[1] == "-f":
        with open(sys.argv[2]) as f:
            urls = [l.strip() for l in f if l.strip()]

    print(f"[*] Scanning {len(urls)} URL(s)...\n")
    all_results = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        for f in as_completed({ex.submit(quick_scan, u): u for u in urls}):
            try:
                all_results.extend(f.result(timeout=60))
            except:
                pass

    print(f"\n[+] {len(all_results)} potential issues:\n")
    for r in all_results:
        print(f"  {r}")

    out = f"scan_{len(urls)}hosts.txt"
    with open(out, "w") as f:
        f.write("\n".join(all_results))
    print(f"\n[+] Saved to {out}")