# Deploy Zentriq on EC2 behind Caddy (HTTPS)

Target: `https://zentriq.duckdns.org` → Caddy → FastAPI + Postgres/pgvector, one audit at a time.

## 1. Server

Ubuntu 22.04/24.04, t3.small or larger (4 GB RAM is the honest minimum for Chromium + Postgres).

Security group inbound: **22**, **80**, **443**. Nothing else.

```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker
```

## 2. DuckDNS

- Create `zentriq` at duckdns.org and point it at the EC2 public IPv4.
- Keep the IP fresh with a cron (DuckDNS gives you a token):

```bash
echo "*/5 * * * * curl -fsS 'https://www.duckdns.org/update?domains=zentriq&token=YOUR_TOKEN&ip=' >/dev/null" | crontab -
```

## 3. Code + env

```bash
git clone <your-repo> zentriq && cd zentriq
cp .env.example .env
```

Set in `.env` (generate fresh secrets):

```bash
python3 -c "import secrets;print('zq_live_'+secrets.token_urlsafe(24))"   # bootstrap API key
python3 -c "import secrets;print('adm_'+secrets.token_urlsafe(16))"       # admin token
```

```ini
ZENTRIQ_DOMAIN=zentriq.duckdns.org
POSTGRES_PASSWORD=<strong-password>
DATABASE_URL=postgresql+asyncpg://zentriq:<strong-password>@db:5432/zentriq
OPENROUTER_API_KEY=sk-or-...
ZENTRIQ_BOOTSTRAP_API_KEY=zq_live_...
ZENTRIQ_ADMIN_TOKEN=adm_...
ZENTRIQ_MAX_CONCURRENCY=1
ZENTRIQ_RUN_TIMEOUT_SEC=240
```

## 4. Launch

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f app
```

Caddy provisions TLS automatically once DNS points at the box. Verify:

```bash
curl -I https://zentriq.duckdns.org/
curl -s https://zentriq.duckdns.org/healthz
```

Open `https://zentriq.duckdns.org/app`, paste the bootstrap key, run an audit.

## 5. Guardrails before sharing the link

- Trial workspaces are created by `/signup` with **5 audits**; the bootstrap workspace limit is in the DB.
- Keep `ZENTRIQ_MAX_CONCURRENCY=1` on 4 GB; two Chromium instances plus Postgres will swap.
- `ZENTRIQ_ALLOW_PRIVATE_TARGETS=false` (default). Never enable it on a public host.
- Rotate the bootstrap key before publishing: change `.env`, then `docker compose -f docker-compose.prod.yml exec app zentriq rotate-key`.
- Backups: `docker compose -f docker-compose.prod.yml exec db pg_dump -U zentriq zentriq > backup.sql` on a cron.
- Optional: put Cloudflare in front for WAF + per-IP rate limits. Caddy itself does not rate-limit.

## 6. Updates

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

Data lives in the `zentriq_pgdata` and `zentriq_data` volumes; rebuilds do not touch runs or reports.

## 7. Demo link for a resume

- The landing page is public; the console needs a workspace key.
- Create a dedicated demo workspace with a low quota, run one audit against a public site, and share the console screenshot/report instead of a live key.
- Never put `ZENTRIQ_BOOTSTRAP_API_KEY` in frontend code.
