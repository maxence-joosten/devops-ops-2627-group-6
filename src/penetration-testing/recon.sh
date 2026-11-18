#!/bin/bash
set -euo pipefail

# ==========================================
# Configuratie
# ==========================================

HOST="bnb1-gent01.vichogent.be"
DOMAIN="vichogent.be"

OUTPUT_DIR="recon-results"
WORDLIST="/usr/share/seclists/Discovery/Web-Content/common.txt"

mkdir -p "$OUTPUT_DIR"

# ==========================================
# Controle dependencies
# ==========================================

for cmd in dig whois openssl curl; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "[ERROR] $cmd is niet geïnstalleerd."
        exit 1
    fi
done

echo "=========================================="
echo "Reconnaissance: $HOST"
echo "=========================================="

# ==========================================
# DNS en basisinformatie
# ==========================================

echo "[1] DNS informatie"

IP=$(dig "$HOST" +short | head -n 1)

if [[ -z "$IP" ]]; then
    echo "[ERROR] Geen IP-adres gevonden."
    exit 1
fi

echo "IP: $IP"

dig "$HOST" +short | tee "$OUTPUT_DIR/dns.txt"
dig -x "$IP" +short | tee "$OUTPUT_DIR/reverse-dns.txt"

whois "$DOMAIN" > "$OUTPUT_DIR/whois.txt"

# ==========================================
# TLS-certificaat
# ==========================================

echo "[2] TLS-certificaat"

openssl s_client \
    -connect "$HOST:443" \
    -servername "$HOST" \
    </dev/null 2>/dev/null |
    openssl x509 -noout -subject -issuer -dates \
    -ext subjectAltName \
    > "$OUTPUT_DIR/tls.txt"

# ==========================================
# HTTP-headers
# ==========================================

echo "[3] HTTP-headers"

curl -sSI "https://$HOST/" \
    > "$OUTPUT_DIR/headers-home.txt"

curl -sSI "https://$HOST/admin" \
    > "$OUTPUT_DIR/headers-admin.txt"

# ==========================================
# Bekende metafiles
# ==========================================

echo "[4] Bekende metafiles"

for p in robots.txt sitemap.xml .well-known/security.txt; do

    echo "== /$p =="

    curl -s -o /dev/null \
        -w "%{http_code} %{size_download}\n" \
        "https://$HOST/$p"

done | tee "$OUTPUT_DIR/metafiles.txt"

# ==========================================
# Web Content Discovery
# ==========================================

echo "[5] Web Content Discovery"

WORDLIST="/usr/share/seclists/Discovery/Web-Content/common.txt"

if [[ -f "$WORDLIST" ]]; then

    ffuf \
        -u "https://$HOST/FUZZ" \
        -w "$WORDLIST" \
        -mc 200,301,302,401,403 \
        -t 5 \
        -rate 5 \
        -of json \
        -o "$OUTPUT_DIR/ffuf-web.json"

else
    echo "[WARNING] Wordlist niet gevonden: $WORDLIST"
fi

# ==========================================
# API Endpoint Discovery
# ==========================================

API_WORDLIST="/usr/share/seclists/Discovery/Web-Content/api/endpoints.txt"

echo "[6] API Endpoint Discovery"

if [[ -f "$API_WORDLIST" ]]; then

    ffuf \
        -u "https://$HOST/api/FUZZ" \
        -w "$API_WORDLIST" \
        -mc 200,201,401,403 \
        -t 5 \
        -rate 5 \
        -of json \
        -o "$OUTPUT_DIR/ffuf-api.json"

else
    echo "[WARNING] API wordlist niet gevonden: $API_WORDLIST"
fi

echo "=========================================="
echo "Reconnaissance afgerond."
echo "Resultaten: $OUTPUT_DIR/"
echo "=========================================="
