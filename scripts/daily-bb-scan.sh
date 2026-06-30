#!/bin/bash
# Daily automated bug bounty scan with VPN
# Starts VPN, scans targets, disconnects VPN, saves results
set -euo pipefail

DATE=$(date +%Y%m%d_%H%M)
OUTDIR=~/bbtools/scan_results/${DATE}
mkdir -p "$OUTDIR"
NUCLEI=~/bbtools/nuclei
TEMPLATES=~/bbtools/nuclei-templates
VPN=~/bbtools/smart-vpn.sh

echo "=== $(date) Daily Bug Bounty Scan ===" | tee "$OUTDIR/summary.txt"

# Start VPN
echo "[*] Starting VPN..." | tee -a "$OUTDIR/summary.txt"
bash "$VPN" start 2>&1 | tee -a "$OUTDIR/summary.txt"
sleep 5

# Verify VPN
if ! ip addr show tun0 2>/dev/null | grep -q "inet "; then
    echo "[!] VPN failed to connect. Aborting." | tee -a "$OUTDIR/summary.txt"
    exit 1
fi
echo "[✓] VPN active" | tee -a "$OUTDIR/summary.txt"

# Targets to scan
TARGETS=(
    "ynab.com"
    "app.ynab.com"
    "staging-app.bany.dev"
    "etoro.com"
    "kayak.com"
    "grammarly.com"
    "monzo.com"
    "render.com"
    "vercel.com"
    "onetrust.com"
    "hostgator.com"
    "bluehost.com"
    "web.com"
    "luno.com"
    "wise.com"
)

# Quick scan on each target
for domain in "${TARGETS[@]}"; do
    echo "" | tee -a "$OUTDIR/summary.txt"
    echo "--- $domain ---" | tee -a "$OUTDIR/summary.txt"
    
    # Check if alive
    HTTP=$(curl -sk -o /dev/null -w '%{http_code}' --connect-timeout 8 "https://$domain" 2>/dev/null || echo "000")
    echo "  HTTP: $HTTP" | tee -a "$OUTDIR/summary.txt"
    
    if [ "$HTTP" != "000" ]; then
        # Run nuclei with info/disclosure templates only (fast)
        timeout 90 "$NUCLEI" -u "https://$domain" \
            -t "$TEMPLATES/http/exposures/" \
            -t "$TEMPLATES/http/misconfiguration/" \
            -silent -no-color -timeout 5 \
            > "$OUTDIR/nuclei_${domain}.txt" 2>/dev/null || true
        
        HITS=$(wc -l < "$OUTDIR/nuclei_${domain}.txt" 2>/dev/null || echo 0)
        echo "  Nuclei: $HITS hits" | tee -a "$OUTDIR/summary.txt"
        [ "$HITS" -gt 0 ] && cat "$OUTDIR/nuclei_${domain}.txt" | tee -a "$OUTDIR/summary.txt"
    fi
done

# Check GitHub for leaked secrets
echo "" | tee -a "$OUTDIR/summary.txt"
echo "--- GitHub Secret Scan ---" | tee -a "$OUTDIR/summary.txt"
TOKEN=$(grep -oP 'github\.com[^@]*:\K[^@]+' ~/.git-credentials 2>/dev/null | head -1 || echo "")
if [ -n "$TOKEN" ]; then
    QUERIES=(
        "ynab.com password OR secret OR token"
        "etoro.com api_key OR secret"
        "monzo.com token OR password"
        "kayak.com secret OR api_key"
    )
    for q in "${QUERIES[@]}"; do
        QENC=$(echo "$q" | sed 's/ /+/g')
        COUNT=$(curl -s -H "Authorization: token $TOKEN" \
            "https://api.github.com/search/code?q=$QENC&per_page=1" \
            2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('total_count',0))" 2>/dev/null || echo "err")
        echo "  '$q': $COUNT" | tee -a "$OUTDIR/summary.txt"
    done
fi

# Disconnect VPN
echo "" | tee -a "$OUTDIR/summary.txt"
echo "[*] Disconnecting VPN..." | tee -a "$OUTDIR/summary.txt"
bash "$VPN" stop 2>&1 | tee -a "$OUTDIR/summary.txt"

echo "=== Scan complete $(date) ===" | tee -a "$OUTDIR/summary.txt"
echo "Results: $OUTDIR" | tee -a "$OUTDIR/summary.txt"