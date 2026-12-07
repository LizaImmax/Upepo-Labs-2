#!/bin/bash
# =====================================================================
# Mavuno Dairy Co-op price board — Compute Engine startup script
# Upepo Labs, GCP Lab 2. Runs as root every time the VM boots.
# =====================================================================
set -u

log() { logger -t price-board "$*"; echo "[price-board] $*"; }

log "Startup script began"

# 1. Install a web server (only the first time)
if ! command -v nginx >/dev/null 2>&1; then
  apt-get update -y && apt-get install -y nginx
  log "nginx installed"
fi

# 2. Read which bucket holds the prices from the VM's metadata
BUCKET=$(curl -fs -H "Metadata-Flavor: Google" \
  "http://metadata.google.internal/computeMetadata/v1/instance/attributes/prices-bucket" || true)
echo "$BUCKET" > /etc/price-board-bucket
log "Prices bucket: ${BUCKET:-NOT SET}"

# 3. Write the script that builds the web page from prices.csv
cat > /usr/local/bin/update-board.sh <<'SCRIPT'
#!/bin/bash
BUCKET=$(cat /etc/price-board-bucket)
OUT=/var/www/html/index.html
TMP=$(mktemp)
NOW=$(TZ=Africa/Nairobi date '+%A %d %B %Y, %H:%M')
HOST=$(hostname)

page_head() {
cat <<HTML
<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="300">
<title>Mavuno Dairy Co-op | Today's Prices</title>
<style>body{font-family:system-ui,sans-serif;background:#f3f8ef;color:#1d3318;margin:0}
header{background:#2f6b1f;color:#fff;padding:20px 24px}h1{margin:0;font-size:24px}
main{max-width:640px;margin:24px auto;padding:0 16px}table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}
th,td{padding:12px;border-bottom:1px solid #dfe9d9;text-align:left}th{background:#e6f0df}.p{font-weight:800;font-size:20px}
.err{background:#fff4e5;border:1px solid #f0c36d;padding:16px;border-radius:10px}small{color:#5e7356}</style></head>
<body><header><h1>Mavuno Dairy Co-operative</h1><div>Official prices · Updated $NOW</div></header><main>
HTML
}

if gcloud storage cp "gs://$BUCKET/prices.csv" "$TMP" --quiet 2> /tmp/price-board-error.txt; then
  {
    page_head
    echo "<table><tr><th>Item</th><th>Unit</th><th>Price (KES)</th><th>Note</th></tr>"
    tail -n +2 "$TMP" | while IFS=, read -r item unit price note; do
      echo "<tr><td>$item</td><td>$unit</td><td class=\"p\">$price</td><td>$note</td></tr>"
    done
    echo "</table><p><small>Served by $HOST. Only prices on this page are official.</small></p></main></body></html>"
  } > "$OUT"
  logger -t price-board "Board updated from gs://$BUCKET/prices.csv"
else
  ERR=$(tr '\n' ' ' < /tmp/price-board-error.txt | cut -c1-400)
  {
    page_head
    echo "<div class=\"err\"><strong>Prices unavailable.</strong> The board could not read today's prices. Please check with the collection centre.</div>"
    echo "<p><small>Served by $HOST.</small></p></main></body></html>"
  } > "$OUT"
  logger -t price-board "ERROR reading gs://$BUCKET/prices.csv: $ERR"
fi
rm -f "$TMP"
SCRIPT
chmod +x /usr/local/bin/update-board.sh

# 4. Refresh the board every 5 minutes, and once now
echo "*/5 * * * * root /usr/local/bin/update-board.sh" > /etc/cron.d/price-board
/usr/local/bin/update-board.sh
systemctl enable --now nginx
log "Startup script finished"
