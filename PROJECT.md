# Nunua Kwangu

**"Nunua Kwangu"** (Swahili: *buy from me*) is a link-in-bio storefront platform for Tanzanian social sellers.
A seller gets a shop at `nunuakwangu.com/store/slug`, shares that link in an Instagram/TikTok/WhatsApp bio, and receives
complete orders instead of losing them in DMs.

The positioning today: **free for sellers, no commission.** The platform is meant to be sustained by voluntary
donations once gateway collections go live.

---

## 1. The problem

Small sellers in Tanzania sell through Instagram, TikTok and WhatsApp. Orders arrive as scattered DMs — no product
catalogue, no cart, no delivery details, no record. Buyers must ask "bei gani?", "ipo?", "unatuma wapi?" before every
purchase, and the seller retypes the same answers all day.

Nunua Kwangu replaces that with one link that shows products, prices, stock and a checkout form, then hands the
finished order to the seller with the money going straight to the seller's own number.

## 2. Who it is for

- **Sellers** — small shops, resellers, boutiques, cosmetics, electronics, shoes. Mobile-first, low data, no app store.
- **Buyers** — people arriving from a social bio link, often on a phone, paying with mobile money.

## 3. How it works

### Seller
1. Registers in under a minute: business name, WhatsApp number, password, and optionally a Lipa Namba (Till).
2. Gets a store link (`/store/slug/`) and a dashboard.
3. Adds categories, products (image, price, optional discount, stock) and promo banners.
4. Shares the link. Manages orders, confirms payments, tracks payouts.

### Buyer
1. Opens `/store/slug/` — sees the shop, banners, categories and products.
2. Adds items to a cart (session-based).
3. Checks out with name, phone, region and delivery address.
4. Pays by mobile money, the seller's Lipa Namba/Till, cash on delivery, or finishes the order on WhatsApp.

## 4. Feature summary

| Area | What exists |
|---|---|
| Public shop | Banners carousel, category filter, search, sorting, quick-view modal, stock and discount badges |
| Cart & checkout | Session cart, delivery details, Tanzania regions API, order success page with payment instructions |
| Payments | Mobile money push (MalipoPay / AzamPay / Selcom), direct Lipa Namba, cash on delivery, WhatsApp order, webhook endpoint |
| Orders | Status flow (pending → confirmed → shipped → delivered / cancelled), payment status, platform fee + seller amount fields |
| Dashboard | Overview metrics, products (with manual display order), banners, orders, settings (branding, Lipa Namba), payouts wallet |
| Auth | Custom user model, login by username **or** phone number |
| Messaging | Pluggable SMS gateways (console, Beem, NextSMS, Africa's Talking) |
| PWA | Installable seller app: manifest, service worker, offline page, generated PNG icons |
| Donations | Dedicated yellow donation page wired to a MalipoPay payment link |

## 5. Architecture

**Stack:** Django 5.1 · PostgreSQL 16 (SQLite fallback) · Redis 7 · Celery · Whitenoise · Tailwind (CDN) · Alpine.js · Pillow

### Django apps

| App | Responsibility |
|---|---|
| `apps/accounts` | Custom `User`, seller registration and login |
| `apps/stores` | `Store`, `Banner`, `StoreSubscriptionPayment`, trial logic |
| `apps/products` | `Category`, `Product`, `ProductImage` |
| `apps/orders` | `Order`, `OrderItem`, `Wallet`, `Payout`, cart, totals, WhatsApp order link |
| `apps/storefront` | Public shop, cart actions, checkout, order success, regions API |
| `apps/dashboard` | Seller panel + PWA endpoints (`manifest.json`, `sw.js`, `offline/`) |
| `apps/gateways` | Payment providers, SMS providers, MalipoPay webhook |
| `apps/events` | Celery tasks and signal wiring |

### URLs

```
/                          platform landing page
/accounts/register|login   seller auth
/dashboard/                seller panel (PWA)
/store/<slug>/             public storefront
/@<slug>/                  301 redirect to /store/<slug>/
/api/tanzania/regions/     delivery regions
/api/gateways/             payment webhooks
/admin/                    Django admin
```

### Data model (core)

`User` → `Store` (1:1) → `Product`, `Category`, `Banner`, `Order`, `Wallet`, `Payout`

- `Order` carries `total_amount`, `platform_fee`, `seller_amount`, `is_settled`.
- `Store` carries trial and subscription fields.
- `Wallet` tracks pending balance and platform fees per store.

## 6. Business model — current state

- The product is presented as **free forever**, funded by donations.
- `PLATFORM_FEE_RATE = 0.015` (1.5%) and the trial/subscription fields still exist in code but are **dormant**.
- Donations are collected through a MalipoPay link configured as `PLATFORM_DONATE_URL`.
- Gateway-based collection and the 1.5% fee are planned for later, once gateway onboarding is complete.

## 7. Configuration

All settings are read from `.env` (see `.env.example`).

| Group | Variables |
|---|---|
| Django | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` |
| Database | `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` |
| Redis / Celery | `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `CELERY_ALWAYS_EAGER` |
| SMS | `SMS_GATEWAY_PROVIDER`, `BEEM_*`, `AFRICAS_TALKING_*`, `NEXTSMS_*` |
| Payments | `PAYMENT_GATEWAY_PROVIDER`, `MALIPOPAY_*`, `AZAMPAY_*`, `SELCOM_*` |
| Platform | `PLATFORM_NAME`, `BASE_URL`, `PLATFORM_SUPPORT_PHONE`, `PLATFORM_LIPA_*`, `PLATFORM_DONATE_URL` |

> If `DB_HOST` cannot be resolved (for example `db` outside Docker), settings fall back to SQLite automatically.

## 8. Running

### Local (SQLite)

```bash
python -m venv venv
venv\Scripts\activate            # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Docker (Postgres + Redis + web + Celery)

```bash
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

## 9. Tests

```bash
python manage.py test apps.accounts apps.dashboard
```

25 tests covering registration (including Lipa Namba), login, dashboard banner, donate page and PWA endpoints.
They run against a throwaway test database.

`test_system.py` is an older end-to-end script that hits the **live** database and creates a store every run —
do not run it against production data.

## 10. Known gaps / next steps

- Platform fee and subscription code paths are dormant and should be reconciled with the free/donation model.
- Payment gateway onboarding (MalipoPay) and webhook reconciliation.
- No product variants, delivery fees, or multi-image galleries in the buy flow yet.
