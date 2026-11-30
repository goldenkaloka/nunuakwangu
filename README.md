# Nunua Kwangu

A modern social-commerce "link-in-bio" storefront platform built with Django, PostgreSQL, and Docker.

## Production deployment

Live at **https://nunuakwangu.mwanachuoshop.com** (Oracle Cloud, Ubuntu 24.04, 1 GB RAM + 2 GB swap). The bare IP `84.12.65.248` redirects to the domain.

### Stack

| Service  | Image                  | Exposure              | Purpose                                   |
|----------|------------------------|-----------------------|-------------------------------------------|
| `nginx`   | `nginx:1.27-alpine`    | public `:80`, `:443`  | TLS termination, reverse proxy, static files, `/media/` cache |
| `certbot` | `certbot/certbot`      | internal              | Let's Encrypt issuance/renewal (webroot)  |
| `web`     | `nunua-kwangu:latest`  | internal `:8000`      | Gunicorn (2 workers × 2 threads)          |
| `celery`  | `nunua-kwangu:latest`  | internal              | Background tasks (SMS, stock)             |
| `db`      | `postgres:16-alpine`   | internal `:5432`      | Primary database                          |
| `redis`   | `redis:7-alpine`       | internal `:6379`      | Celery broker/result backend              |
| `rustfs`  | `rustfs/rustfs:1.0.5`  | internal `:9000-9001` | S3-compatible object storage for media    |

Only ports 80 and 443 are published to the host. Postgres, Redis, and RustFS are
reachable only inside the Compose network. Every service uses
`restart: unless-stopped`, and the Docker daemon is enabled at boot.

### Files

- `Dockerfile` – Python 3.12 app image (Gunicorn entrypoint).
- `docker-compose.prod.yml` – full production stack with health checks and limits.
- `docker/entrypoint.sh` – runs migrations, `collectstatic`, and RustFS bucket init.
- `docker/nginx.conf` – TLS, HTTP→HTTPS redirect, ACME webroot, proxy, gzip,
  static caching, `/media/` proxy cache.
- `docker/nginx.bootstrap.conf` – HTTP-only config used only to issue the first
  certificate.
- `.env.production.example` – template for the server-side `.env`.
- `deploy/fixtures/initial_data_no_wallets.json` – exported legacy data (no wallets).
- `deploy/fixtures/wallets.json` – wallet balances restored separately.
- `deploy/load_legacy.py` – signal-safe fixture importer.

### First-time deploy

```bash
# On the server, as a user with Docker access
cd /opt/nunua_kwangu
cp .env.production.example .env   # then fill in every CHANGE_ME
chmod 600 .env

sudo docker compose -f docker-compose.prod.yml build
sudo docker compose -f docker-compose.prod.yml up -d db redis rustfs
sudo docker compose -f docker-compose.prod.yml run --rm web python manage.py migrate
sudo docker compose -f docker-compose.prod.yml run --rm --no-deps \
  -v /opt/nunua_kwangu/deploy:/app/deploy:ro \
  web python manage.py shell < deploy/load_legacy.py
sudo docker compose -f docker-compose.prod.yml run --rm web python manage.py sync_media
sudo docker compose -f docker-compose.prod.yml run --rm web python manage.py optimize_images
sudo docker compose -f docker-compose.prod.yml run --rm web python manage.py fix_media_headers
sudo docker compose -f docker-compose.prod.yml up -d
```

`load_legacy.py` imports stores, products, orders, and users with the `Order`
post-save signal disconnected, so a data import never queues SMS or deducts
stock for historical orders. Wallets are restored afterwards from
`wallets.json` because the `Store` signal creates them automatically.

### TLS (Let's Encrypt)

The bootstrap nginx config serves the ACME webroot on port 80. Issue the first
certificate, then swap in the TLS config:

```bash
cd /opt/nunua_kwangu
# 1. start with the HTTP/ACME-only config
cp docker/nginx.bootstrap.conf docker/nginx.conf
sudo docker compose -f docker-compose.prod.yml exec -T nginx nginx -t
sudo docker compose -f docker-compose.prod.yml exec -T nginx nginx -s reload

# 2. issue the certificate through the ACME webroot
sudo docker compose -f docker-compose.prod.yml run --rm --entrypoint certbot certbot \
  certonly --webroot -w /var/www/certbot -d nunuakwangu.mwanachuoshop.com \
  --email admin@mwanachuoshop.com --agree-tos --no-eff-email --non-interactive

# 3. restore the TLS config (docker/nginx.conf in the repo) and reload
#    e.g. git checkout -- docker/nginx.conf, or copy it from your workstation
sudo docker compose -f docker-compose.prod.yml exec -T nginx nginx -t
sudo docker compose -f docker-compose.prod.yml exec -T nginx nginx -s reload
```

On the live server `docker/nginx.conf` is already the TLS config, and
`docker/nginx.conf.pre-ssl.bak` is a rollback copy of the config that was active
before TLS. The block above only needs re-running if the certificate or the
nginx config is lost.

The `certbot` service renews every 12h (`--webroot`), and nginx reloads its
config every 6h, so renewals are picked up without intervention. Verify with
`certbot renew --dry-run --no-random-sleep-on-renew` and
`openssl s_client -connect 127.0.0.1:443 -servername nunuakwangu.mwanachuoshop.com`.

`.env` must use `ALLOWED_HOSTS=nunuakwangu.mwanachuoshop.com,...`,
`CSRF_TRUSTED_ORIGINS=https://nunuakwangu.mwanachuoshop.com`,
`SECURE_COOKIES=True`, and `BASE_URL=https://nunuakwangu.mwanachuoshop.com`.

### Updating the app

```bash
cd /opt/nunua_kwangu
sudo docker compose -f docker-compose.prod.yml build web
sudo docker compose -f docker-compose.prod.yml up -d web celery
sudo docker compose -f docker-compose.prod.yml exec -T web python manage.py migrate
sudo docker compose -f docker-compose.prod.yml restart nginx
```

### Media: RustFS + WebP

- Uploads are converted to **WebP** (`quality=82`, `method=6`, max side 1600 px)
  by `nunua_kwangu/imaging.py`; tune with `IMAGE_WEBP_QUALITY`,
  `IMAGE_WEBP_METHOD`, and `IMAGE_MAX_SIDE` in `.env`.
- Files are stored in the RustFS bucket `nunua-media`.
- Django returns `/media/<key>` URLs; nginx proxies them to RustFS, forces
  `image/webp`, and caches them for 30 days (`X-Cache-Status` header).
- `sync_media` uploads existing local media; `optimize_images` rewrites image
  fields to WebP; `fix_media_headers` repairs Content-Type/Cache-Control on
  already-uploaded objects.
- The bucket name is hardcoded in `docker/nginx.conf`; keep
  `RUSTFS_BUCKET=nunua-media` unless you also edit nginx.

### Payments: WisoPay

WisoPay is the default gateway (`PAYMENT_GATEWAY_PROVIDER=wisopay`); MalipoPay
stays available by switching that variable. Set in `.env`:

```bash
PAYMENT_GATEWAY_PROVIDER=wisopay
WISOPAY_API_KEY=dpay_test_...        # dpay_live_... in production
WISOPAY_BASE_URL=https://api.wisopay.io
WISOPAY_WEBHOOK_SECRET=whsec_...
```

- Checkout sends a mobile-money prompt (`POST /v1/payments`) using the order
  number as `merchant_reference` and `Idempotency-Key`, so retries never charge
  twice. The payment id (`TXN-...`) is stored in `Order.payment_reference`.
- The buyer can poll `POST /.../verify-payment/`, which calls
  `GET /v1/payments/{id}` and only marks the order paid on `COMPLETED`.
- Webhook: `POST /api/gateways/wisopay/webhook/` with
  `X-Wisopay-Signature = hex(HMAC_SHA256(raw_body, WISOPAY_WEBHOOK_SECRET))`.
  The handler re-checks the payment with the API before confirming, and ignores
  amount mismatches. Register that URL in the WisoPay portal.
- Payouts use `POST /v1/payouts` with `Idempotency-Key: payout-<reference>`.
  Accounts that are not phone numbers (Lipa/Till) are left for manual payout.
- Without `WISOPAY_API_KEY` the gateway reports `not_configured`: nothing is
  marked paid automatically.

### Operations

```bash
# Status, logs, health
sudo docker compose -f docker-compose.prod.yml ps
sudo docker compose -f docker-compose.prod.yml logs -f --tail=100 web celery nginx
curl http://127.0.0.1/healthz          # {"status": "ok"}

# Database backup / restore
sudo docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump -U nunua nunua_kwangu_db | gzip > backup-$(date +%F).sql.gz
gunzip -c backup-2026-11-21.sql.gz | \
  sudo docker compose -f docker-compose.prod.yml exec -T db psql -U nunua nunua_kwangu_db
```

### Known limitations

- **TLS is terminated at nginx**, which also sends HSTS and redirects HTTP to
  HTTPS, so `SECURE_SSL_REDIRECT`/`SECURE_HSTS_SECONDS` are intentionally unset
  in Django (avoiding duplicate headers).
- **SMS uses the console gateway** (`SMS_GATEWAY_PROVIDER=console`). Configure
  Beem, NextSMS, or Africa's Talking credentials in `.env` to send real SMS.
- **Payment gateway credentials** are empty until you paste the WisoPay
  `WISOPAY_API_KEY` and `WISOPAY_WEBHOOK_SECRET` into `.env`; until then
  checkout records the order but nothing is charged automatically.
- `manage.py check --deploy` may still flag HTTPS-only settings that are handled at
  nginx (redirect, HSTS); the Django-side warnings are expected.

### Local development

```bash
python -m venv venv
venv\Scripts\activate            # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Local runs use SQLite and the filesystem media backend (`USE_S3_MEDIA=False`).
