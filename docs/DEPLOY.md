# Deploy Zentriq (Azure VM / EC2, Caddy, automatic HTTPS)

## Live instance

| | |
| --- | --- |
| URL | `https://172-197-248-204.sslip.io` |
| Host | Azure Ubuntu 24.04, 2 vCPU / 8 GB, 60 GB disk |
| Stack | `docker-compose.prod.yml` (app + pgvector + Caddy) |
| TLS | Let's Encrypt via Caddy, `sslip.io` DNS (no domain purchase needed) |
| Backups | `~/backup.sh` nightly at 03:15, 7-day retention |

`sslip.io` maps `172-197-248-204.sslip.io` to the VM's public IP, so Caddy can
request a trusted certificate immediately. When you attach a real domain, change
`ZENTRIQ_DOMAIN` in `.env`, run `docker compose -f docker-compose.prod.yml up -d`,
and Caddy provisions the new certificate automatically.

## Azure (current path)

1. **VM**: Ubuntu 24.04, B2s or larger (2 vCPU / 8 GB is comfortable for Chromium + Postgres).
2. **Networking**: NSG inbound allow **22**, **80**, **443**. Nothing else — Postgres and the app port stay private.
3. **Docker**: `curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker $USER` (re-login).
4. **Code**: copy the repo to `~/zentriq` (the bundle excludes `.env`, `.git`, `docs/` and `data/`).
5. **Env**: `cp .env.example .env`, then set at minimum:

```ini
ZENTRIQ_DOMAIN=172-197-248-204.sslip.io
POSTGRES_PASSWORD=<random-hex>
DATABASE_URL=postgresql+asyncpg://zentriq:<random-hex>@db:5432/zentriq
OPENROUTER_API_KEY=sk-or-...
ZENTRIQ_BOOTSTRAP_API_KEY=zq_live_...
ZENTRIQ_ADMIN_TOKEN=adm_...
ZENTRIQ_WEBHOOK_TOKEN=whk_...
ZENTRIQ_MAX_CONCURRENCY=1
ZENTRIQ_RUN_TIMEOUT_SEC=240
```

Generate secrets:

```bash
python3 -c "import secrets;print('zq_live_'+secrets.token_urlsafe(24))"
python3 -c "import secrets;print('adm_'+secrets.token_urlsafe(18))"
python3 -c "import secrets;print('whk_'+secrets.token_urlsafe(18))"
python3 -c "import secrets;print(secrets.token_hex(16))"   # POSTGRES_PASSWORD
```

6. **Launch**:

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f app
curl -fsS https://$ZENTRIQ_DOMAIN/healthz
```

The first build downloads Chromium (~2.3 GB image, 4–8 min on 2 vCPU). Later
builds reuse the browser layer.

7. **Persistence & restarts**: `restart: unless-stopped` on all services, Docker
enabled at boot, data in named volumes (`zentriq_pgdata`, `zentriq_data`).

## Operations

```bash
# update code (keeps .env and data)
cd ~/zentriq && docker compose -f docker-compose.prod.yml up -d --build

# logs
docker compose -f docker-compose.prod.yml logs -f app caddy

# backup now
~/backup.sh && ls -lh ~/backups

# top up a workspace without a billing provider
curl -X POST https://$ZENTRIQ_DOMAIN/api/v1/admin/workspaces/<id>/quota \
  -H "X-Admin-Token: $ZENTRIQ_ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"monthly_audit_limit": 30, "reset_usage": true}'
```

Workspace ids are in `GET /api/v1/me` for the caller, or in Postgres:

```bash
docker compose -f docker-compose.prod.yml exec db psql -U zentriq -d zentriq \
  -c "select id, name, plan, monthly_audit_limit from workspaces;"
```

## Model cost note

The Models page shows the workspace's OpenRouter balance. On a near-zero balance only the default
openai/gpt-4o-mini is affordable; larger models return HTTP 402 and the planner falls back to the
deterministic heuristic. Top up OpenRouter before offering model choice in a demo.

## Guardrails before sharing the link

- Trial signups are capped at **5 audits**; failed/interrupted runs are refunded automatically.
- Per-IP signup/login rate limits and monthly quotas are enabled.
- `ZENTRIQ_ALLOW_PRIVATE_TARGETS=false` — never enable it on a public host.
- Keep `ZENTRIQ_MAX_CONCURRENCY=1` on 2 vCPU.
- Rotate `ZENTRIQ_BOOTSTRAP_API_KEY` before publicising and never put it in frontend code.
- Caddy does not rate-limit; put Cloudflare in front if the link gets traffic.

## EC2 / DuckDNS variant

Same compose file:

1. Ubuntu 22.04/24.04, security group inbound **22**, **80**, **443**.
2. DuckDNS: create `zentriq`, point it at the instance IP, keep it fresh:

```bash
echo "*/5 * * * * curl -fsS 'https://www.duckdns.org/update?domains=zentriq&token=YOUR_TOKEN&ip=' >/dev/null" | crontab -
```

3. Set `ZENTRIQ_DOMAIN=zentriq.duckdns.org` in `.env`.
4. `docker compose -f docker-compose.prod.yml up -d --build`.
5. Verify: `curl -I https://zentriq.duckdns.org/` and `curl -s .../healthz`.

## Updating the code on a server without a git remote

Package locally (exclude `.env`, `.git`, `data`, `docs`), upload, extract over
`~/zentriq` — existing `.env` and Docker volumes are untouched — then rebuild:

```bash
tar -czf zentriq.tar.gz --exclude .env --exclude .git --exclude data --exclude docs .
scp zentriq.tar.gz azureuser@<host>:~/
ssh azureuser@<host> 'cd ~/zentriq && tar -xzf ~/zentriq.tar.gz && docker compose -f docker-compose.prod.yml up -d --build'
```
