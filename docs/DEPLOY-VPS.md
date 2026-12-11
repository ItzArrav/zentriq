# Deploy Zentriq on the HostPapa VPS (nginx + Let's Encrypt)

## Live instance

| | |
| --- | --- |
| URL | `https://zentriq.duckdns.org` |
| Host | HostPapa Ubuntu VPS, 2 GB RAM / 40 GB disk |
| Stack | `docker-compose.vps.yml` (app + pgvector + Mailpit) |
| Proxy | host nginx, separate `server` block (the VPS already serves a portfolio site) |
| TLS | Let's Encrypt via certbot, DuckDNS + `sslip.io` |

Both `zentriq.duckdns.org` and `66-63-179-102.sslip.io` resolve to the VPS and
are covered by the same Let's Encrypt certificate. sslip.io works without DNS;
DuckDNS is the public URL. When you add another domain, add it to `server_name`
and rerun certbot with `--expand`.

## Why nginx instead of Caddy

The VPS already runs nginx for `portoflio2277.duckdns.org`. Replacing nginx with
Caddy would take over ports 80/443 and break that site. Instead, Zentriq gets its
own nginx `server` block and the app listens on `127.0.0.1:8000`. The portfolio
site is untouched.

## 1. Server prep

```bash
# Docker
curl -fsSL https://get.docker.com | sh
systemctl enable --now docker

# 2 GB swap (the box has 2 GB RAM; Chromium + Postgres need headroom)
fallocate -l 2G /swapfile2 || dd if=/dev/zero of=/swapfile2 bs=1M count=2048
chmod 600 /swapfile2
mkswap /swapfile2
swapon /swapfile2
grep -q '/swapfile2' /etc/fstab || echo '/swapfile2 none swap sw 0 0' >> /etc/fstab
```

Allow 22/80/443 if ufw is active:

```bash
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
```

## 2. Code and environment

```bash
git clone https://github.com/ItzArrav/zentriq.git /opt/zentriq
cd /opt/zentriq
cp .env.example .env
```

Set at minimum in `.env`:

```ini
POSTGRES_PASSWORD=<random-hex>
DATABASE_URL=postgresql+asyncpg://zentriq:<random-hex>@db:5432/zentriq
ZENTRIQ_DOMAIN=zentriq.duckdns.org
PUBLIC_BASE_URL=https://zentriq.duckdns.org
OPENROUTER_SITE_URL=https://zentriq.duckdns.org
OPENROUTER_API_KEY=sk-or-...
ZENTRIQ_BOOTSTRAP_API_KEY=zq_live_...
ZENTRIQ_ADMIN_TOKEN=adm_...
ZENTRIQ_SECRET_KEY=...
ZENTRIQ_MAX_CONCURRENCY=1
ZENTRIQ_DATA_DIR=/app/data
MAILPIT_API_URL=http://mailpit:8025
```

`DATABASE_URL` and `POSTGRES_PASSWORD` must contain the same password. The app
reads `DATABASE_URL` from `.env`; the db container reads `POSTGRES_PASSWORD`.

## 3. Launch

```bash
cd /opt/zentriq
docker compose -f docker-compose.vps.yml up -d --build
docker compose -f docker-compose.vps.yml logs -f app
curl -fsS http://127.0.0.1:8000/healthz
```

The first build downloads Chromium (a few minutes). Later builds reuse the
browser layer.

## 4. nginx site

Copy `deploy/nginx-zentriq.conf` to `/etc/nginx/sites-available/zentriq` and
enable it:

```bash
cp deploy/nginx-zentriq.conf /etc/nginx/sites-available/zentriq
ln -sf /etc/nginx/sites-available/zentriq /etc/nginx/sites-enabled/zentriq
nginx -t
systemctl reload nginx
curl -s -o /dev/null -w '%{http_code}\n' \
  -H 'Host: zentriq.duckdns.org' http://127.0.0.1/healthz
```

The config sets `proxy_buffering off` so the console's SSE run stream works.

## 5. TLS

```bash
certbot --nginx -d zentriq.duckdns.org -d 66-63-179-102.sslip.io \
  --non-interactive --agree-tos --redirect
nginx -t && systemctl reload nginx
curl -fsS https://zentriq.duckdns.org/healthz
```

## 6. Demo database and artifacts (optional)

To load the demo workspaces/runs:

```bash
# with only Postgres running
docker compose -f docker-compose.vps.yml up -d db
docker compose -f docker-compose.vps.yml exec -T db \
  psql -U zentriq -d zentriq < zentriq-demo.sql

# start the app
docker compose -f docker-compose.vps.yml up -d

# screenshots / run artifacts
docker compose -f docker-compose.vps.yml cp zentriq-data.tgz \
  app:/tmp/zentriq-data.tgz
docker compose -f docker-compose.vps.yml exec -T app \
  sh -lc 'mkdir -p /app/data && tar -C /app/data -xzf /tmp/zentriq-data.tgz'
```

The dump is a `pg_dump --no-owner --no-privileges` of the local database, so it
restores into the empty `zentriq` database. The bootstrap key in `.env` matches
the key hash in the dump.

## 7. Verify

```bash
curl -fsS https://zentriq.duckdns.org/healthz
curl -fsS -o /dev/null -w '%{http_code}\n' \
  https://zentriq.duckdns.org/admin
curl -fsS -H "X-Admin-Token: $ZENTRIQ_ADMIN_TOKEN" \
  https://zentriq.duckdns.org/api/v1/admin/overview
```

Open `/app` with the bootstrap key and `/admin` with the admin token.

## 8. Update

```bash
cd /opt/zentriq
git pull --ff-only
docker compose -f docker-compose.vps.yml up -d --build
```

## Troubleshooting

### `password authentication failed for user "zentriq"`

Make sure `.env` `DATABASE_URL` and `POSTGRES_PASSWORD` match, then align the
role password (without printing it):

```bash
cd /opt/zentriq
PW="$(grep -m1 '^POSTGRES_PASSWORD=' .env | cut -d= -f2-)"
docker compose -f docker-compose.vps.yml exec -T db \
  psql -U zentriq -d postgres -c "ALTER USER zentriq WITH PASSWORD '$PW';"
docker compose -f docker-compose.vps.yml restart app
```

### Port 80/443 already in use

The VPS already runs nginx for the portfolio. Keep nginx and use the Zentriq
`server` block; do not start the Caddy service from `docker-compose.prod.yml` on
this host.

### Memory pressure

The box has 2 GB RAM. Keep `ZENTRIQ_MAX_CONCURRENCY=1`, keep the 2 GB swap file,
and stop the VS Code server (`pkill -f vscode-server`) before a long audit if
needed. The app + Postgres + Chromium fit with swap, but not with many parallel
runs.

### DuckDNS and sslip.io

Both `zentriq.duckdns.org` and `66-63-179-102.sslip.io` are live and covered by
the same certificate. To add another domain:

1. Point the domain at `66.63.179.102`.
2. Add it to `server_name` in `/etc/nginx/sites-available/zentriq`.
3. `certbot --nginx -d <new-domain> -d zentriq.duckdns.org -d 66-63-179-102.sslip.io --expand --non-interactive --agree-tos --redirect`
4. Update `PUBLIC_BASE_URL` and `OPENROUTER_SITE_URL` in `.env`, then restart the app.
