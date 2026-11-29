# Tisian

**Tisian** is a Tanzanian food-delivery and ride-hailing platform: order from
restaurants, or book a bodaboda, bajaji or car with the fare shown before you
confirm.

Separate Django project from Nunua Kwangu, sharing the same stack conventions:
Django 5.2, SQLite, Tailwind (CDN), Leaflet + OpenStreetMap, mobile-money
friendly.

## Features

### Food
- Restaurant list with search, open/closed state, delivery fee and prep time.
- Menu categories and items (price, photo, availability).
- Session cart (one restaurant per order), checkout with delivery details.
- Live location picker at checkout: tap the map or use the device location to pin
  the exact delivery spot; the address auto-fills via reverse geocoding.
- Mobile money only (M-Pesa, Mixx by Yas, Airtel Money, HaloPesa) — no cash.
- Order tracking link with polling: pending → accepted → preparing → on the way → delivered.
- Restaurant dashboard: menu management, order lifecycle, today's revenue, open/close toggle,
  and a map link to the customer's pinned delivery location.
- Restaurant signup in one form (account + restaurant created together).

### Rides
- Request page with an OpenStreetMap picker (pickup/dropoff), geolocation and
  reverse geocoding via Nominatim.
- Distance-based fare estimate shown live: Bodaboda, Bajaji and Car rates in
  `settings.RIDE_FARES`; road distance = straight line × 1.3.
- Ride lifecycle: requested → accepted → arrived → in progress → completed
  (or cancelled). Enforced server-side with an atomic accept.
- Driver dashboard: go online, see open requests for their vehicle type, accept,
  call the rider, advance the ride.
- Rider tracking page shows driver name, vehicle, plate and phone once accepted.

### Accounts
- Custom user with phone as the login identifier (also falls back to username for
  staff).
- Restaurant-owner and driver signup flows; role-based dashboards.

## Quick start

From this directory (`tisian/`):

```bash
# install deps if needed
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo          # demo restaurants, menus, drivers
python manage.py createsuperuser    # admin (prompts for phone too)
python manage.py runserver
```

Open http://127.0.0.1:8000/ .

### Demo accounts (after `seed_demo`)

| Role | Phone | Password |
|---|---|---|
| Restaurant - Mama Asha Kitchen | 0713000001 | tisian123 |
| Restaurant - Bella Pizza | 0713000002 | tisian123 |
| Restaurant - Zanzibar Spice | 0713000003 | tisian123 |
| Restaurant - Nyama Choma Hub | 0713000004 | tisian123 |
| Driver - car (Toyota Noah) | 0713000009 | tisian123 |
| Driver - bodaboda | 0713000010 | tisian123 |

Customers do not need accounts: ordering and ride requests work with a phone
number and a tracking link.

## Routes

```
/                          landing (food + rides)
/food/                     restaurants
/food/r/<slug>/            restaurant menu + cart
/food/checkout/            delivery details
/food/o/<token>/           order tracking
/restaurant/               restaurant dashboard (login)
/rides/                    ride request + map
/rides/r/<token>/          ride tracking
/rides/drive/              driver dashboard (login)
/accounts/login|register/… phone auth and signups
/admin/                    Django admin
```

## Tests

```bash
python manage.py test
```

Covers phone login, both signup flows, cart/checkout totals, checkout location
pinning, vendor order transitions, fare maths, ride creation, driver
accept/complete flow and invalid transitions (22 tests).

## Configuration

Copy `.env.example` to `.env` for production:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret (change in production) |
| `DEBUG` | `1` in dev, `0` in production |
| `ALLOWED_HOSTS` | Comma-separated hosts |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated HTTPS origins behind a proxy |

Ride fares live in `tisian/settings.py`:

```python
RIDE_FARES = {
    'bodaboda': {'base': 1000, 'per_km': 500, 'min': 1500, ...},
    'bajaji':   {'base': 2000, 'per_km': 700, 'min': 2500, ...},
    'car':      {'base': 3000, 'per_km': 900, 'min': 4000, ...},
}
ROAD_DISTANCE_FACTOR = 1.3
```

## Demo photos

Hero, restaurant cover and menu photos in `static/img/` and `static/img/demo/`
come from Wikimedia Commons (freely licensed; individual files keep their
license/attribution on Commons). `seed_demo` copies them into the restaurants'
and menu items' image fields the first time it runs; uploaded photos are never
overwritten.

## Known limitations

- Status updates use polling (8-10s), not websockets.
- No payment gateway integration yet: food orders record the chosen mobile-money
  provider (M-Pesa, Mixx by Yas, Airtel Money, HaloPesa) and are collected on
  delivery; there is no cash option. Rides are paid to the driver by mobile money.
- Geocoding uses the public Nominatim instance (respect its 1 request/second
  policy); swap in a paid provider for production traffic.
- No push notifications; riders/drivers keep a tracking page open.
