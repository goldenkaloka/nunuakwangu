"""Picha halisi za bidhaa kwa maduka ya mfano (zilizopakuliwa kutoka mtandaoni)."""

from pathlib import Path

from django.core.files.base import ContentFile

ASSET_DIR = Path(__file__).resolve().parent / 'demo_assets'

# slug ya duka -> {slug ya bidhaa: faili la picha}
DEMO_PRODUCT_IMAGES = {
    'jumanne': {
        'apple-iphone-15-pro-max-256gb-titanium': 'iphone15pro.jpg',
        'samsung-galaxy-s24-ultra-512gb-ai': 'galaxy_s24_ultra.jpg',
        'apple-airpods-pro-2nd-gen-usb-c': 'airpods_pro.jpg',
        'anker-20000mah-powerbank-65w-fast-charge': 'anker_powerbank.jpg',
        'air-jordan-4-retro-black-cat-premium': 'jordan4_black_cat.jpg',
        'adidas-yeezy-boost-350-v2-onyx': 'yeezy_350_onyx.jpg',
        'nike-air-force-1-07-triple-white': 'air_force_1.jpg',
        'viatu-vya-ngozi-vya-chelsea-boots-brown': 'chelsea_boots.jpg',
        'shati-la-pamba-la-linen-summer-casual': 'linen_shirt.jpg',
        'suti-ya-kisasa-ya-slim-fit-italian-navy-blue': 'navy_suit.jpg',
        'smart-watch-ultra-2-amoled-gps': 'smartwatch_ultra.jpg',
        'saa-ya-kifahari-ya-ngozi-curren-chronograph': 'curren_watch.jpg',
    },
    'juma-fashions': {
        'air-jordan-4-retro-black-cat': 'jordan4_black_cat.jpg',
        'summer-linen-casual-shirt': 'linen_shirt.jpg',
        'smart-watch-ultra-series-9': 'smartwatch_ultra.jpg',
        'classic-leather-wallet-belt-combo': 'leather_wallet_set.jpg',
    },
}


def load_demo_image(filename):
    path = ASSET_DIR / filename
    return ContentFile(path.read_bytes(), name=filename)
