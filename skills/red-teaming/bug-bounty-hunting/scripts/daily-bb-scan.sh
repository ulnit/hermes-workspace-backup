#!/bin/bash
# Automated bug bounty daily scan pipeline
# Runs: HTTP probe → nuclei info scan → GitHub secrets check
# Designed for resource-constrained environments (Raspberry Pi).
# Output: ~/bbtools/scan_results/YYYYMMDD/

set -euo pipefail

DATE=$(date +%Y%m%d)
OUTDIR=~/bbtools/scan_results/${DATE}
mkdir -p "$OUTDIR"

NUCLEI=~/bbtools/nuclei
TEMPLATES=~/bbtools/nuclei-templates

# Top bug bounty targets — edit this list as programs change
TARGETS=(
    "ynab.com"
    "etoro.com"
    "kayak.com"
    "grammarly.com"
    "monzo.com"
    "render.com"
    "vercel.com"
    "onetrust.com"
    "bitgo.com"
    "hostgator.com"
    "bluehost.com"
    "web.com"
    "snapnames.com"
    "luno.com"
    "wise.com"
)

echo "=== $(date) Starting daily scan ===" > "$OUTDIR/summary.txt"

for domain in "${TARGETS[@]}"; do
    echo "" >> "$OUTDIR/summary.txt"
    echo "--- $domain ---" >> "$OUTDIR/summary.txt"
    
    # Quick HTTP probe
    LIVE=$(curl -sk -o /dev/null -w '%{http_code}' --connect-timeout 5 "https://$domain" 2>/dev/null || echo "000")
    echo "  Main site: HTTP $LIVE" >> "$OUTDIR/summary.txt"
    
    # Quick nuclei scan (info/exposure/misconfig templates only — fast pass)
    echo "  Running nuclei (info templates)..." >> "$OUTDIR/summary.txt"
    timeout 120 "$NUCLEI" -u "https://$domain" \
        -t "$TEMPLATES/http/exposures/" \
        -t "$TEMPLATES/http/misconfiguration/" \
        -t "$TEMPLATES/dns/" \
        -duc -silent -no-color \
        -timeout 5 -rl 30 \
        >> "$OUTDIR/nuclei_${domain}.txt" 2>/dev/null || true
    
    HITS=$(wc -l < "$OUTDIR/nuclei_${domain}.txt" 2>/dev/null || echo 0)
    echo "  Nuclei hits: $HITS" >> "$OUTDIR/summary.txt"
done

echo "" >> "$OUTDIR/summary.txt"
echo "=== Scan complete $(date) ===" >> "$OUTDIR/summary.txt"

cat "$OUTDIR/summary.txt"