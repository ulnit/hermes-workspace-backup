#!/bin/bash
# autoscan.sh — One-command bug bounty pipeline
# Usage: ./autoscan.sh <domain> [output_dir]

set -euo pipefail

DOMAIN="${1:-}"
OUTDIR="${2:-./scan_${DOMAIN}_$(date +%Y%m%d_%H%M)}"

if [ -z "$DOMAIN" ]; then
  echo "Usage: ./autoscan.sh <target-domain>"
  exit 1
fi

SKILLDIR="$(dirname "$(readlink -f "$0")")"

mkdir -p "$OUTDIR"

echo "============================================"
echo "  Hermes Bug Bounty Scanner"
echo "  Target: $DOMAIN"
echo "============================================"

# Step 1: Subdomain enumeration
echo "[1/3] Enumerating subdomains..."
python3 "$SKILLDIR/subenum.py" "$DOMAIN" | tee "$OUTDIR/subenum.log"
cp "subs_${DOMAIN}.txt" "$OUTDIR/subdomains.txt" 2>/dev/null || true
SUBS=$(wc -l < "$OUTDIR/subdomains.txt" 2>/dev/null || echo 0)
echo "  Found $SUBS subdomains"

# Step 2: Live HTTP probe
echo "[2/3] Probing live services..."
LIVE="$OUTDIR/live.txt"; > "$LIVE"
while read -r sub; do
  for proto in https http; do
    S=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 5 --max-time 10 "$proto://$sub" 2>/dev/null || echo "000")
    if [ "$S" != "000" ]; then
      echo "$proto://$sub [$S]" | tee -a "$LIVE"
      break
    fi
  done
done < "$OUTDIR/subdomains.txt"
LIVE_C=$(wc -l < "$LIVE" 2>/dev/null || echo 0)
echo "  Found $LIVE_C live hosts"

# Step 3: Vulnerability scanning
echo "[3/3] Scanning vulnerabilities..."
python3 "$SKILLDIR/vulnscan.py" -f "$LIVE" | tee "$OUTDIR/vulnscan.log"

echo ""
echo "Done! Results: $OUTDIR/"