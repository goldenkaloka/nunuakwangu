# PRD — Nunua Kwangu Social Commerce (Instagram-style)

**Version:** 1.0
**Date:** 2026-12-04
**Owner:** Founder / Product
**Status:** In build — Phase 2 complete (feed + Studio publishing)

---

## 1. Vision

Nunua Kwangu becomes the place where Tanzanian sellers **post products like they post on Instagram**, and buyers **discover and buy them in the same feed**.

Every post is a product. Every product has a link. Posting is as easy as Instagram; checkout is as safe as Nunua Salama.

**One-line:** *Instagram ya biashara — kila post ni bidhaa, kila bidhaa ina link.*

## 2. Problem

- Small sellers in Tanzania already sell through WhatsApp Status, Instagram and TikTok. They understand **posting**, not "managing a marketplace".
- Existing marketplaces feel foreign, cold and complicated. Sellers churn because there is no daily reason to open the app.
- Sellers have no easy way to turn a phone photo into a clean, priced, shareable product post with a working link.
- Buyers cannot discover small sellers outside social media, and links in bios are messy.

## 3. Goals

1. Make posting a product as familiar as an Instagram post (≤ 60 seconds).
2. Make every post shoppable with an automatic `/l/NK<id>/` link.
3. Give buyers a familiar feed (home / explore / profile) instead of a catalogue.
4. Drive daily seller engagement through orders, money, messages and "post of the day".
5. Keep the web as the public discovery surface (SEO + sharing); keep the app as the seller studio + operations tool.

### Non-goals (for now)

- Full CapCut-style video editor (timeline, keyframes, effects).
- Multi-seller cart / single checkout across stores.
- Livestream commerce.
- iOS app.
- Web-based post composer (app only in Phase 1–2).

## 4. Personas

| Persona | Needs | Success |
|---|---|---|
| **Mama Zawadi** — sells clothes from Kariakoo, uses WhatsApp Status | Post fast, look professional, get a link, see orders | Posts 3×/week, opens app daily for orders |
| **Juma** — electronics, Instagram-savvy | Feed that looks like IG, reels, reach | Gets views from Explore, sells without ads |
| **Buyer (Asha)** — scrolls on phone, pays M-Pesa | Familiar feed, trust, simple checkout | Finds product, pays, tracks order |

## 5. Product structure

### Web (public, `nunuakwangu.mwanachuoshop.com`)

Instagram-like ecommerce. Mobile-first, low-data, Swahili.

| Route | Page | Description |
|---|---|---|
| `/` | Home feed | Product posts from active stores, commerce-first |
| `/gundua/` | Explore + search | One discovery page: grid by category/region, plus results for products, stores and posts |
| `/duka/<slug>/` | Store redirect | 301 to the canonical storefront at `/store/<slug>/` |
| `/post/<id>/` | Product landing | Shared-post link: media, caption, price, buy, store link |
| `/tafuta/` | Search redirect | 301 to `/gundua/?q=...`; search and explore are one page |
| `/kwa-wauzaji/` | Seller landing | The old marketing landing page |

Existing storefronts are the single canonical store page at `/store/<slug>/` (products, product pages and checkout). Feed, post and store links all resolve to that design.

### App (Flutter seller app)

Studio + operations. No social feed.

| Tab | Purpose |
|---|---|
| Home ("Leo") | Orders, balance, tasks of the day |
| Products | List, add, edit |
| **+ / Studio** | Pick media → basic edit → attach product → publish to web feed + share sheet |
| Orders | Fulfil, deliver, OTP |
| Money | Wallet, payouts, history |

### The bridge

```
App Studio → POST /api/seller/v1/posts/ → Post published on web feed
                                       → auto link /l/NK<product_id>/
                                       → share sheet (WhatsApp, IG, TikTok, FB, X)
```

## 6. User journeys

### 6.1 Seller posts a product (app)

1. Seller taps `+`.
2. Picks photo(s) from gallery or camera.
3. Basic editing: crop, rotate, brightness, 5–10 filters, text/price sticker.
4. Selects existing product or creates one inline (name, price, stock).
5. Caption (prefilled with product name + price).
6. Publishes.
7. Post appears on web feed; share sheet opens with image + `/l/NK<id>/` link.
8. Seller can also share to WhatsApp Status / IG / TikTok.

**Acceptance:** publish takes ≤ 60s; post visible on web within 5s; link resolves to product page.

### 6.2 Buyer discovers and buys (web)

1. Buyer opens `/`, scrolls feed.
2. Sees post with price + "Nunua".
3. Taps post → post detail or product page.
4. Adds to cart / buys → store checkout (existing flow).
5. Pays via WisoPay (mobile money / card).
6. Tracks order via `/store/<slug>/track/`.

**Acceptance:** from feed to checkout ≤ 3 taps; checkout works on 3G; no new buyer fee.

## 7. Information architecture

```
/                         feed (commerce-first)
/gundua/                  discovery + search (grid, filters, results)
/tafuta/?q=               301 → /gundua/?q=
/duka/<slug>/             301 → /store/<slug>/
/post/<id>/               shared product landing
/store/<slug>/            canonical storefront (one design)
/store/<slug>/p/<slug>/   product page
/store/<slug>/checkout/   checkout (guest)
/l/NK<id>/                short product link
```

## 8. Data model (Phase 1)

New app: `apps/feed`.

```python
Post:
    store        FK Store (related_name='posts')
    caption      TextField (blank)
    is_published Boolean (default True)
    created_at   DateTime
    updated_at   DateTime
    views_count  PositiveInteger

PostMedia:
    post         FK Post (related_name='media')
    image        ImageField(upload_to='posts/')
    video        FileField(null, blank)          # Phase 3
    media_type   CharField choices image|video
    order        PositiveInteger

PostProduct:
    post         FK Post (related_name='post_products')
    product      FK Product
    order        PositiveInteger
    unique_together (post, product)

Like:
    post, user (FK auth user), created_at
    unique_together (post, user)

Comment:
    post, user, body, created_at, is_hidden

Save:
    post, user, created_at
    unique_together (post, user)

Follow:
    follower (user), store, created_at
    unique_together (follower, store)

Story (Phase 3):
    store, image/video, expires_at
```

Rules:
- A post must have ≥ 1 media.
- A published post must have ≥ 1 product (for shoppability) — allow 0 only for editorial posts by admin.
- Media is converted to WebP (reuse `nunua_kwangu.imaging.to_webp`).
- Deleting a product does not delete the post; `PostProduct` cascades.

## 9. API (seller app)

Base: `/api/seller/v1/` (existing token auth via `seller_required`).

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `posts/` | multipart: `caption`, `product_id`, `images[]`; JSON also accepted | post JSON (201) |
| GET | `posts/` | — | seller's latest 60 posts |
| GET | `posts/<id>/` | — | post JSON |
| POST | `posts/<id>/` | multipart or JSON: `caption`, `is_published`, `images[]` | post JSON |
| POST | `posts/<id>/delete/` | — | `{"deleted": true}` |
| GET | `posts/<id>/share/` | — | canonical product link + share message |

`product_id` must belong to the authenticated seller's store. A post needs
either a photo or a product (the Studio requires both). Uploads are capped at
8 MB each and 6 media items per post.

Post JSON:
```json
{
  "id": 12,
  "caption": "Shati la kitenge — TZS 25,000",
  "url": "https://nunuakwangu.mwanachuoshop.com/post/12/",
  "product": {"id": 5, "name": "...", "price": 25000, "url": "/store/duka/p/shati/", "short_url": "/l/NK5/"},
  "media": [{"url": "...", "type": "image"}],
  "likes": 3, "comments": 1, "created_at": "..."
}
```

## 10. UI spec

### 10.1 Feed card

```
[avatar] Duka la Juma                    ···
┌──────────────────────────────────────────┐
│              media 4:5                   │
└──────────────────────────────────────────┘
[bag] [store] [share]              TZS 25,000
**Duka la Juma** Shati la kitenge ... Zaidi
saa 2
```

- Instagram-style card: edge-to-edge, no rounded card, no border/shadow on desktop.
- Aspect ratio 4:5; images lazy-loaded; WebP.
- Action row uses line icons where likes/comments/share used to sit: bag = Nunua, store = Tembelea duka, paper plane = OS share.
- Price sits on the right of the action row, always visible above the fold.
- No like, comment, save or follow buttons on the buyer card.
- Caption is trimmed to ~125 characters; "Zaidi" expands it inline, Instagram style.
- "Nunua" (bag) goes straight to the product page; "Duka" (store) goes to `/store/<slug>/`.
- Share opens the OS share sheet with the short product link; no account needed.

### 10.2 Store page

- There is exactly one store page: the canonical storefront at `/store/<slug>/`.
- `/duka/<slug>/` is a 301 redirect to it, so old feed/store links never show a second design.
- Same header, typography, white canvas and footer on the store page, product page and shared `/post/<id>/` landing.
- Store page shows products, not a social post grid.
- Follow/comment/like are not part of the buyer store page; WhatsApp is the direct contact path.

### 10.3 Studio (app)

- Photo picker: gallery or camera, up to 2000 px, quality 90.
- Basic edit: aspect ratio (4:5, 1:1, 16:9), five filters
  (Original, Angaza, Baridi, Monokrom, Vivid) and a brightness slider.
- Product selector (active products only; single product per post).
- Caption field (max 2,200 characters).
- Publish → success panel → share sheet.
- The share poster keeps the seller's original product photo, adds only the
  price tag, and the message stays `product name + link`.

### 10.4 Responsive & adaptive (app)

- Window-size classes: compact `< 600`, medium `600–999`, expanded `≥ 1000`.
- Compact phones and folded foldables use a 6-item bottom bar; the labels
  scale down instead of overflowing at 280–300 px widths.
- Medium (tablets, unfolded foldables, split-screen) and expanded (desktop)
  switch to a side rail — icon-only on medium, labelled on expanded.
- Content is centred in a readable column (620 / 900 / 1180 px) so cards and
  forms do not stretch edge to edge on large windows.
- Home, Studio and Pesa use two-pane layouts on wide windows; Oda and Bidhaa
  use responsive grids (2 columns on phones, up to 4–6 on desktop).
- Login shows a branded panel beside the form from 860 px; below that it is a
  single centred, scrollable column.
- Bottom sheets are capped at 620 px on wide windows; dialogs keep their
  intrinsic width. All screens remain scrollable on short landscape windows.
- Layout reacts live to fold/unfold, window resize and rotation through
  `MediaQuery` and `LayoutBuilder`; no fixed device assumptions.

## 11. Ranking (Phase 1)

Simple, explainable:

```
score = recency (hours) + product views + purchases + locality + store responsiveness
```

- Buyer-facing social engagement (likes/comments/saves/follows) is not shown and does not drive ranking.
- No pay-to-win in Phase 1.
- Boosted posts (paid) only in Phase 4, clearly labelled "Imetangazwa".

## 12. Moderation & trust

- Report button on every post and profile.
- Admin queue for reported posts/profiles.
- Rate limit posting (max 20/day/seller).
- Block phone numbers/links in any future seller-side message inbox.
- Verified badge for KYC-approved stores.

## 13. Phases & acceptance criteria

### Phase 1 — Web feed core (done)

- [x] `apps.feed` with models + migrations.
- [x] `/` feed (published posts, active stores, paginated).
- [x] `/duka/<slug>/` 301 → `/store/<slug>/` (one canonical store page).
- [x] `/post/<id>/` shared product landing using storefront chrome.
- [x] `/gundua/` discovery grid with category filter, plus search results for products, stores and posts.
- [x] `/kwa-wauzaji/` old landing.
- [x] Like / save / follow endpoints retained for future, but removed from the buyer UI.
- [x] Admin registration.
- [x] New products auto-create a feed post (`is_auto`); backfill command.
- [x] Tests: model rules, feed visibility, product landing, store redirect, no social UI.

**Acceptance:** a post created in admin (or shell) appears on `/`, its product link resolves, and checkout still works.

### Phase 2 — Studio publish (app + API, done)

- [x] `POST /api/seller/v1/posts/` multipart (and JSON).
- [x] Flutter studio screen: pick → edit → product → caption → publish.
- [x] Share sheet after publish.
- [x] Post appears on web immediately.
- [x] Seller API tests for create/list/update/share/delete and ownership.

### Phase 2.5 — Commerce-first buyer surface (done)

- [x] Feed card shows only product/store/buy actions; no like/comment/save/share/follow.
- [x] Caption clamped to two lines with inline "Zaidi" expand.
- [x] One header (no "Kwako / Unafuata / Gundua" floating tab bar).
- [x] Mobile bottom nav: Nyumbani, Gundua, Uza/Duka (search lives inside Gundua).
- [x] Guest checkout remains the only buyer path; no login prompts on feed, store, post or product pages.
- [x] Comments removed from the buyer UI; WhatsApp is the direct contact path.
- [x] Home feed shuffles products randomly per visit (seed + pk snapshot), infinite scroll loads the next page without repeats, and a "Bidhaa mpya" pill appears when newer posts exist.
- [x] Store, product and shared-post pages use the same storefront header/footer/typography.

### Phase 3 — Engagement (deferred, seller-side only)

- [ ] Seller notifications for orders and payout events.
- [ ] Product insights (views, purchases).
- [ ] Stories (24h) — only if it does not add buyer accounts.
- [ ] Optional guest-local follows (cookie/localStorage), never account-gated.

### Phase 4 — Growth

- [ ] Reels/video (Media3 Transformer on Android).
- [ ] Boosted posts.
- [ ] Seller leaderboards / weekly report.

## 14. Technical constraints

- Django 5.2, Python, Postgres, Redis, Celery (+ beat), RustFS (S3) media, nginx, Docker.
- Templates: server-rendered Django + Tailwind CDN (existing `templates/base.html`).
- Images: WebP via `nunua_kwangu.imaging.to_webp`, max side 1600, quality 82.
- Mobile-first; assume 3G and low-end Android.
- Payments: WisoPay (`PAYMENT_GATEWAY_PROVIDER=wisopay`), buyer pays listed price only.
- Seller app: Flutter (Android only), `image_picker`, `share_plus`, `http`, `shared_preferences`.
- Timezone: `Africa/Dar_es_Salaam`.
- Language: Swahili UI, English code.

## 15. Existing codebase map

| Area | Path |
|---|---|
| Settings | `nunua_kwangu/settings.py` |
| URLs root | `nunua_kwangu/urls.py` |
| Landing (to move) | `templates/landing.html`, `landing_page` view |
| Storefront views | `apps/storefront/views.py` |
| Storefront URLs | `apps/storefront/urls.py` |
| Store model | `apps/stores/models.py` |
| Product model | `apps/products/models.py` |
| Orders / wallet / payouts | `apps/orders/models.py`, `apps/orders/services.py` |
| Payout task | `apps/orders/tasks.py` |
| Seller API | `apps/api/views.py`, `apps/api/posts.py`, `apps/api/urls.py` |
| Feed app | `apps/feed/` (`models.py`, `views.py`, `signals.py`) |
| Studio screen | `seller_app/lib/screens/studio_screen.dart` |
| Share sheet / poster | `seller_app/lib/widgets/share_sheet.dart` |
| Base template | `templates/base.html` |
| Flutter app | `seller_app/lib/` |
| Share sheet (price tag) | `seller_app/lib/widgets/share_sheet.dart` |
| Compose (prod) | `docker-compose.prod.yml` |

## 16. Deployment

Server: `ubuntu@84.12.65.248`, app `/opt/nunua_kwangu`, compose `docker-compose.prod.yml`.

```
scp changed files → /opt/nunua_kwangu/...
docker compose -f docker-compose.prod.yml build web
docker compose -f docker-compose.prod.yml up -d --force-recreate web celery celery-beat
docker compose -f docker-compose.prod.yml exec -T web python manage.py migrate
```

Verify: `https://nunuakwangu.mwanachuoshop.com/healthz` → 200.

## 17. Open decisions

1. Buyer accounts: not required for any buyer action. Checkout is guest-only; social endpoints remain in code but are not exposed in the buyer UI.
2. Web composer: not in Phase 1 (app only).
3. Comments: removed from the buyer UI; WhatsApp is the contact path. Models/endpoints retained for a future seller-side inbox.
4. Video: Phase 4 (Media3 Transformer, Android).
5. Commission: 3.5% proposed, payout free ≥ TZS 100,000; not yet applied.

## 18. How another AI should continue

1. Read this PRD, then `PRD`-related files in §15.
2. Do **not** change payout/commission logic unless explicitly asked.
3. Phase 1 + Phase 2.5 checklists in §13 are the source of truth.
4. Run `python manage.py test apps.feed apps.orders apps.gateways` before deploying.
5. Keep the seller app free of social feed — Studio lives in the app, feed lives on web.
6. Never break `/store/<slug>/` checkout or `/l/NK<id>/` links.
7. Keep the buyer surface guest-only: no login-gated like/comment/save/follow, and one canonical store page at `/store/<slug>/`.
8. After code changes, rebuild the Docker image (code is baked in) and recreate `web celery celery-beat`.
