# Nuclei Focused Templates for Raspberry Pi

The full 13,103-template set is too slow to parse on Raspberry Pi (45+ seconds per target just for template loading). This focused subset of ~1,000 templates covers the most valuable vulnerability classes and loads in ~3 seconds.

## Creation Script

```bash
#!/bin/bash
# Run once to create focused template directory
FOCUS_DIR="/home/sean/bbtools/nuclei-focus"
TEMPLATES="/home/sean/bbtools/nuclei-templates"
mkdir -p "$FOCUS_DIR"

# 1. Copy by name pattern (highest-value individual templates)
for pattern in takeover git-exposure env-exposure default-login admin-panel \
               cors-misconfig path-traversal open-redirect debug-exposure \
               config-exposure; do
    find "$TEMPLATES" -name "*${pattern}*" -type f -exec cp {} "$FOCUS_DIR/" \;
done

# 2. Copy full category directories
for cat in exposures/configs exposures/logs exposures/tokens misconfiguration/kubernetes; do
    find "$TEMPLATES/http/$cat" -name "*.yaml" -type f -exec cp {} "$FOCUS_DIR/" \;
done

echo "Focused templates: $(find "$FOCUS_DIR" -name '*.yaml' | wc -l)"
```

## Template Counts

| Source | Count |
|--------|-------|
| takeover patterns | ~50 |
| git-exposure | ~10 |
| env-exposure | ~15 |
| default-login | ~100 |
| admin-panel | ~80 |
| cors-misconfig | ~30 |
| path-traversal | ~20 |
| open-redirect | ~15 |
| debug-exposure | ~5 |
| config-exposure | ~150 |
| exposures/configs/ | ~210 |
| exposures/logs/ | ~70 |
| exposures/tokens/ | ~220 |
| **Total** | **~977** |

## Usage

```bash
# Scan with focused templates
nuclei -u "https://target.com" \
  -t /home/sean/bbtools/nuclei-focus \
  -severity medium,high,critical \
  -timeout 10 -no-interactsh -silent

# With proxy
nuclei -u "https://target.com" \
  -t /home/sean/bbtools/nuclei-focus \
  -proxy "http://ip:port" \
  -severity medium,high,critical \
  -timeout 10 -no-interactsh -silent
```

## Ultra-Focused Subset (142 Templates — ~8s/Target)

For quick first-pass scanning, an ultra-focused 142-template set covers only the absolute highest-signal templates: takeovers, git/env/config exposure, debug endpoints, admin panels, open redirects, path traversal, CORS, and Kubernetes dashboards. See the creation script above but with a narrower pattern list.

```bash
# Ultra creation: only takeover + exposure + admin + redirect + traversal + CORS
FOCUS_DIR="/home/sean/bbtools/nuclei-ultra"
mkdir -p "$FOCUS_DIR"
# Takeover templates (ALL)
find nuclei-templates/http/takeovers -name '*.yaml' -exec cp {} "$FOCUS_DIR/" \;
# Key exposure patterns
for pattern in git-exposure env-exposure dotenv config-json wp-config debug phpinfo trace admin login wp-admin open-redirect path-traversal lfi cors kubelet kubernetes dashboard; do
    find nuclei-templates/http -name "*${pattern}*" -name '*.yaml' | head -5 | while read f; do cp "$f" "$FOCUS_DIR/"; done
done
```

## Performance (Raspberry Pi arm64)

| Templates | Load Time | Per-Target | 18 Targets |
|-----------|-----------|------------|------------|
| Full (13,103) | 60-120s | — | Times out |
| Focused (977) | ~3s | ~45s | ~13 min |
| **Ultra (142)** | ~1s | **~8s** | **~2.5 min** |

**Tiered scanning strategy on Pi:**
1. **Ultra (142)** → first pass, 8s/target. Catches takeovers, exposure, admin panels, redirects, traversal, CORS, k8s. 2.5 min for 18 targets.
2. **Focused (977)** → second pass if ultra found nothing suspicious. 45s/target. 13 min for 18 targets.
3. **Full (13,103)** → only when you have a specific high-value target with confirmed exploitable surface and are running on non-Pi hardware.

## Proxy vs Direct Scanning (Pi Performance)

**Direct scanning is strongly preferred on Pi.** Residential IPs reach most Bugcrowd targets. Proxy rotation adds latency and dead proxies cause 120-second timeouts per target.

| Method | 142 templates | 977 templates | Reliability |
|--------|---------------|---------------|-------------|
| Direct (no proxy) | ~8s | ~45s | ✅ High |
| Proxy (alive) | ~15s | ~60s | ⚠️ Medium |
| Proxy (dead) | 120s timeout | 120s timeout | ❌ Fail |

**Scanning pattern (proven reliable on Pi):**
```bash
# Sequential loop — more reliable than threaded rotator scripts
for target in $(cat targets.txt); do
    timeout 60 nuclei -u "$target" \
        -t /home/sean/bbtools/nuclei-ultra \
        -severity medium,high,critical \
        -timeout 10 -no-interactsh -silent
done
```

**Shell output is buffered in background processes.** When running nuclei as a background process, stdout may not flush until the process exits. Always check output files directly (`cat scan_results/nuclei_*.txt`) rather than relying on `process action=log`. Running multiple nuclei instances simultaneously crashes the Pi — always `pkill -9 -f nuclei` before retrying.

**nuclei_rotator.py exists but underperforms the sequential shell loop on Pi.** Thread-based concurrent scanning with proxy rotation adds overhead (3 threads × proxy latency × template parsing). Use the shell loop above unless you specifically need IP rotation for anti-rate-limiting on a single target.

## When to Use Full Templates

Only use the full 13K template set when:
- You have a specific high-value target with confirmed exploitable surface
- You're running on a non-Pi machine with more CPU/RAM
- You've exhausted both ultra and focused sets and need deeper coverage