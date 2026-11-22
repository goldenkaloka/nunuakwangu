"""Buyer-facing storefront experiences.

Each experience is a preset: an ordered list of section templates plus the
chrome (header/footer) and page classes. Presets live in code so adding a new
one is a single entry here and a set of section partials — no database tables.
"""

DEFAULT_EXPERIENCE = 'classic'

EXPERIENCES = {
    'classic': {
        'key': 'classic',
        'label': 'Classic',
        'tagline': 'Mpangilio wa kawaida, rahisi na wa haraka.',
        'description': (
            'Bango moja la ofa, kategoria juu, na gridi ya bidhaa zote. '
            'Mteja anafika na kuona bidhaa mara moja.'
        ),
        'points': ['Gridi ya bidhaa zote', 'Utafutaji wa haraka', 'Quick view ya bidhaa'],
        'header': 'storefront/partials/classic_header.html',
        'footer': 'storefront/partials/store_footer.html',
        'product_template': 'storefront/product_detail.html',
        'page_class': (
            'min-h-screen bg-[#FAF9F6] text-slate-900 selection:bg-[#FFDD00] '
            'selection:text-black flex flex-col justify-between overflow-x-hidden max-w-full'
        ),
        'main_class': (
            'flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 '
            'py-5 sm:py-7 space-y-6'
        ),
        'sections': [
            'storefront/sections/classic_hero.html',
            'storefront/sections/classic_products.html',
        ],
    },
    'brand': {
        'key': 'brand',
        'label': 'Brand',
        'tagline': 'Muonekano safi wa kimataifa unaoweka bidhaa mbele.',
        'description': (
            'Nafasi nyingi nyeupe, picha kubwa za bidhaa na maandishi makubwa '
            'yenye utulivu. Mteja anazingatia ubora wa bidhaa yako kabla ya bei.'
        ),
        'points': ['Picha kubwa za bidhaa', 'Mpangilio safi wa rangi moja', 'Link za moja kwa moja'],
        'header': 'storefront/partials/brand_header.html',
        'footer': 'storefront/partials/brand_footer.html',
        'product_template': 'storefront/product_detail_brand.html',
        'page_class': (
            'min-h-screen bg-white text-slate-900 selection:bg-slate-200 '
            'selection:text-black flex flex-col justify-between overflow-x-hidden max-w-full'
        ),
        'main_class': 'flex-1 w-full',
        'sections': [
            'storefront/sections/brand_hero.html',
            'storefront/sections/brand_featured.html',
            'storefront/sections/brand_story.html',
            'storefront/sections/brand_products.html',
        ],
    },
}


def get_experience(key):
    """Return the preset for ``key``, falling back to Classic."""
    return EXPERIENCES.get(key, EXPERIENCES[DEFAULT_EXPERIENCE])


def is_valid_experience(key):
    return key in EXPERIENCES


def experience_cards():
    """Presets in display order for the seller chooser."""
    return list(EXPERIENCES.values())
