#!/usr/bin/env bash
# Host-level egress lockdown for the Zentriq app container.
#
# Application-level SSRF checks protect against DNS rebinding at request time,
# but the container itself must not be able to reach cloud metadata, loopback
# or RFC1918 networks even if a browser exploit bypasses Playwright routing.
# Requires root on the Docker host (iptables). Idempotent; pass --remove to undo.
set -euo pipefail

APP_IP="${ZENTRIQ_APP_IP:-172.30.0.4}"
DB_IP="${ZENTRIQ_DB_IP:-172.30.0.2}"
MAILPIT_IP="${ZENTRIQ_MAILPIT_IP:-172.30.0.3}"
CHAIN="ZENTRIQ-EGRESS"
IN_CHAIN="ZENTRIQ-EGRESS-IN"

if [[ "${1:-}" == "--remove" ]]; then
  iptables -D DOCKER-USER -j "$CHAIN" 2>/dev/null || true
  iptables -D INPUT -j "$IN_CHAIN" 2>/dev/null || true
  iptables -F "$CHAIN" 2>/dev/null || true
  iptables -X "$CHAIN" 2>/dev/null || true
  iptables -F "$IN_CHAIN" 2>/dev/null || true
  iptables -X "$IN_CHAIN" 2>/dev/null || true
  echo "Removed $CHAIN / $IN_CHAIN"
  exit 0
fi

iptables -N "$CHAIN" 2>/dev/null || true
iptables -F "$CHAIN"
iptables -N "$IN_CHAIN" 2>/dev/null || true
iptables -F "$IN_CHAIN"

# Allow only the database and local mailpit from the app container before
# dropping private ranges (including other containers on the same bridge).
iptables -A "$CHAIN" -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
iptables -A "$CHAIN" -s "$APP_IP" -d "$DB_IP" -p tcp --dport 5432 -j RETURN
iptables -A "$CHAIN" -s "$APP_IP" -d "$MAILPIT_IP" -p tcp -m multiport --dports 1025,8025 -j RETURN

# Cloud metadata (AWS/GCP/Azure), loopback, carrier-grade NAT and RFC1918.
for blocked in \
  169.254.0.0/16 \
  100.64.0.0/10 \
  127.0.0.0/8 \
  10.0.0.0/8 \
  172.16.0.0/12 \
  192.168.0.0/16 \
  0.0.0.0/8; do
  iptables -A "$CHAIN" -s "$APP_IP" -d "$blocked" -j DROP
done
iptables -A "$CHAIN" -s "$APP_IP" -j RETURN

# Also prevent the app container from reaching services bound on the host.
# Allow established replies to host/nginx connections first (published port +
# health checks would otherwise time out).
iptables -A "$IN_CHAIN" -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
# Allow auditing the deployment's own public site (requests to the host's
# public IP hit nginx on the host, not an external network).
HOST_HTTP_IP="${ZENTRIQ_HOST_HTTP_IP:-$(getent ahostsv4 "${ZENTRIQ_DOMAIN:-zentriq.duckdns.org}" | awk 'NR==1{print $1}')}"
if [[ -n "$HOST_HTTP_IP" ]]; then
  iptables -A "$IN_CHAIN" -s "$APP_IP" -d "$HOST_HTTP_IP" -p tcp -m multiport --dports 80,443 -j RETURN
fi
iptables -A "$IN_CHAIN" -s "$APP_IP" -j DROP

if ! iptables -C DOCKER-USER -j "$CHAIN" 2>/dev/null; then
  iptables -I DOCKER-USER 1 -j "$CHAIN"
fi
if ! iptables -C INPUT -j "$IN_CHAIN" 2>/dev/null; then
  iptables -I INPUT 1 -j "$IN_CHAIN"
fi

echo "Applied egress firewall: app $APP_IP -> db $DB_IP / mailpit $MAILPIT_IP only; metadata/RFC1918 blocked."
