import io
from PIL import Image, ImageDraw, ImageFont
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from apps.stores.models import Store, Banner
from apps.products.models import Product, Category

User = get_user_model()

def generate_product_image(title, subtitle, category_name, bg_color=(24, 28, 36), accent_color=(255, 221, 0)):
    """Generates a clean, modern e-commerce product mockup image."""
    width, height = 700, 700
    img = Image.new('RGB', (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Background gradient or subtle inner frame
    margin = 28
    draw.rectangle(
        [(margin, margin), (width - margin, height - margin)],
        outline=(50, 56, 70),
        width=2
    )

    # Accent decorative badge at top left
    badge_rect = [(margin + 20, margin + 20), (margin + 170, margin + 55)]
    draw.rectangle(badge_rect, fill=accent_color)
    draw.text((margin + 32, margin + 28), category_name.upper()[:16], fill=(0, 0, 0))

    # Center circle for product icon / graphic feel
    center_x, center_y = width // 2, height // 2 - 20
    radius = 160
    draw.ellipse(
        [(center_x - radius, center_y - radius), (center_x + radius, center_y + radius)],
        fill=(36, 42, 54),
        outline=(70, 78, 96),
        width=3
    )

    # Draw large letters in the center circle
    initials = "".join([w[0] for w in title.split()[:3]]).upper()
    draw.text((center_x - 40, center_y - 25), initials, fill=accent_color)

    # Product Title (Wrap text simply)
    words = title.split()
    line1 = " ".join(words[:4])
    line2 = " ".join(words[4:]) if len(words) > 4 else ""

    draw.text((margin + 30, height - 120), line1, fill=(255, 255, 255))
    if line2:
        draw.text((margin + 30, height - 90), line2, fill=(200, 205, 215))

    # Subtitle / Specs
    draw.text((margin + 30, height - 55), subtitle[:45], fill=accent_color)

    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=90)
    filename = f"{title.lower().replace(' ', '_')[:30]}.jpg"
    return ContentFile(buffer.getvalue(), name=filename)


def generate_banner_image(headline, subheadline, cta_badge, bg_color=(15, 23, 42), accent_color=(255, 221, 0)):
    """Generates a sleek landscape e-commerce carousel banner."""
    width, height = 1200, 480
    img = Image.new('RGB', (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Decorative background geometric shapes
    draw.polygon([(850, 0), (1200, 0), (1200, 480), (700, 480)], fill=(28, 36, 52))
    draw.polygon([(1000, 0), (1200, 0), (1200, 480), (900, 480)], fill=(38, 48, 68))
    draw.ellipse([(950, 80), (1180, 310)], outline=accent_color, width=4)

    # CTA tag badge
    draw.rectangle([(80, 70), (280, 105)], fill=accent_color)
    draw.text((95, 78), cta_badge.upper(), fill=(0, 0, 0))

    # Headline
    draw.text((80, 140), headline, fill=(255, 255, 255))
    draw.text((80, 210), subheadline, fill=(203, 213, 225))

    # Features list or trust indicators
    draw.text((80, 300), "✓ Malipo Rahisi ya M-Pesa & Tigo Pesa   ✓ Uwasilishaji Nchi Nzima   ✓ Bidhaa Halisi 100%", fill=accent_color)

    # Button Mockup
    btn_rect = [(80, 360), (280, 420)]
    draw.rectangle(btn_rect, fill=accent_color)
    draw.text((110, 380), "AGIZA SASA ->", fill=(0, 0, 0))

    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=90)
    filename = f"banner_{headline.lower().replace(' ', '_')[:25]}.jpg"
    return ContentFile(buffer.getvalue(), name=filename)


class Command(BaseCommand):
    help = "Seeds comprehensive, high-quality demo data for seller 'jumanne' with banners, categories, and products."

    def handle(self, *args, **options):
        self.stdout.write("Anza kuweka data za mfano kwa duka la 'jumanne'...")

        # 1. Fetch or create User 'jumanne'
        user, created = User.objects.get_or_create(
            username='jumanne',
            defaults={
                'email': 'jumanne@nunuakwangu.tz',
                'phone_number': '0616622485',
                'is_seller': True,
                'first_name': 'Jumanne',
                'last_name': 'Mrema',
            }
        )
        if created or not user.has_usable_password():
            user.set_password('jumanne123')
            user.save()
            self.stdout.write(self.style.SUCCESS("✓ Mtumiaji 'jumanne' amesasishwa."))

        # 2. Store for 'jumanne'
        store, s_created = Store.objects.get_or_create(
            slug='jumanne',
            defaults={
                'owner': user,
                'name': 'Jumanne Express Store',
                'bio': 'Duka rasmi la elektroniki, sneakers za kijanja, na mitindo mipya Tanzania.',
                'location': 'Kariakoo Msimbazi, Dar es Salaam',
                'whatsapp_number': '255616622485',
                'phone_number': '0616622485',
                'instagram_handle': '@jumanne_store_tz',
                'tiktok_handle': '@jumanne_official',
                'theme_color': '#0F172A',
                'lipa_namba_type': 'M-Pesa Till',
                'lipa_namba_number': '8899001',
                'lipa_namba_name': 'JUMANNE EXPRESS STORE',
                'is_verified': True,
                'is_active': True,
                'views_count': 380,
            }
        )
        # Always ensure name and key attributes are set
        store.name = 'Jumanne Express Store'
        store.owner = user
        store.is_verified = True
        store.is_active = True
        store.save()

        # 3. Categories
        cat_defs = [
            ("Elektroniki & Simu", "elektroniki-simu"),
            ("Viatu & Sneakers", "viatu-sneakers"),
            ("Nguo & Mitindo", "nguo-mitindo"),
            ("Saa & Vifaa Vidogo", "saa-vifaa-vidogo"),
        ]
        cat_objs = {}
        for cname, cslug in cat_defs:
            cat, _ = Category.objects.get_or_create(store=store, slug=cslug, defaults={'name': cname})
            cat_objs[cslug] = cat
        self.stdout.write(self.style.SUCCESS(f"✓ Kategoria {len(cat_objs)} zimethibitishwa."))

        # 4. Promo Banners for Carousel
        store.banners.all().delete()
        banner_data = [
            {
                'title': 'FLASH SALE YA WIKI - PUNGUZO HADI 35%',
                'subtitle': 'Pata simu za kisasa, AirPods, na vifaa bora kwa bei nafuu ya kipekee.',
                'cta_badge': 'OFA MAALUM',
                'cta_text': 'Nunua Ofa Hii',
                'bg_color': (15, 23, 42),
                'order': 1
            },
            {
                'title': 'SNEAKERS ZA KIJANJA & VIATU 2026',
                'subtitle': 'Jordan 4, Yeezy Boost, na Air Force 1 asili. Vaa kwa hadhi ya juu.',
                'cta_badge': 'NEW ARRIVALS',
                'cta_text': 'Tazama Sneakers',
                'bg_color': (20, 24, 33),
                'order': 2
            },
            {
                'title': 'MITINDO MIPYA & SUTI ZA KISASA',
                'subtitle': 'Mashati mepesi ya linen na suti za kiitaliano kwa bei nafuu ya Kariakoo.',
                'cta_badge': 'TRENDING NOW',
                'cta_text': 'Gundua Mitindo',
                'bg_color': (26, 32, 44),
                'order': 3
            },
        ]

        for b in banner_data:
            img = generate_banner_image(b['title'], b['subtitle'], b['cta_badge'], bg_color=b['bg_color'])
            Banner.objects.create(
                store=store,
                title=b['title'],
                subtitle=b['subtitle'],
                image=img,
                cta_text=b['cta_text'],
                is_active=True,
                display_order=b['order']
            )
        self.stdout.write(self.style.SUCCESS(f"✓ Mabango {len(banner_data)} yamewekwa kwenye carousel."))

        # 5. Products (12 realistic products across categories)
        store.products.all().delete()
        product_list = [
            # Elektroniki
            {
                'name': 'Apple iPhone 15 Pro Max 256GB Titanium',
                'category': cat_objs['elektroniki-simu'],
                'price': 3200000,
                'discount_price': 2850000,
                'stock': 8,
                'description': 'Simu asili ya Apple ikiwa na chip ya A17 Pro, kamera yenye nguvu ya 48MP na muundo wa Titanium. Mteja akiagiza, huipata ndani ya saa 24 na warranty kamili ya mwaka 1.',
                'is_featured': True,
                'spec': '256GB • Titanium Black • Brand New'
            },
            {
                'name': 'Samsung Galaxy S24 Ultra 512GB AI',
                'category': cat_objs['elektroniki-simu'],
                'price': 2950000,
                'discount_price': 2650000,
                'stock': 6,
                'description': 'Simu yenye Galaxy AI, S-Pen iliyojengewa ndani, na skrini ya 6.8 inch Dynamic AMOLED 2X. Mteja akichagua simu hii, huifurahia kwa upigaji picha na kazi zote nzito.',
                'is_featured': True,
                'spec': '512GB • Titanium Gray • S-Pen'
            },
            {
                'name': 'Apple AirPods Pro (2nd Gen) USB-C',
                'category': cat_objs['elektroniki-simu'],
                'price': 620000,
                'discount_price': 540000,
                'stock': 15,
                'description': 'Vifaa vya masikioni vyenye Active Noise Cancellation na sauti halisi ya Spatial Audio. Mteja akiweka masikioni, hufurahia muziki bila kelele za nje.',
                'is_featured': True,
                'spec': 'USB-C MagSafe Case • ANC'
            },
            {
                'name': 'Anker 20,000mAh PowerBank 65W Fast Charge',
                'category': cat_objs['elektroniki-simu'],
                'price': 150000,
                'discount_price': 120000,
                'stock': 20,
                'description': 'Chaja ya dharura yenye uwezo mkubwa wa kuchaji simu na laptop kwa kasi ya 65W. Mteja akiwa safarini, huendelea kuwa hewani bila wasiwasi wa chaji.',
                'is_featured': False,
                'spec': '65W Power Delivery • 20000mAh'
            },
            # Viatu & Sneakers
            {
                'name': 'Air Jordan 4 Retro "Black Cat" Premium',
                'category': cat_objs['viatu-sneakers'],
                'price': 220000,
                'discount_price': 185000,
                'stock': 14,
                'description': 'Sneakers maarufu za Black Cat zenye ubora wa juu wa ngozi ya suede. Mteja akizivaa hizi, huonekana maridadi na mwenye hadhi ya kipekee popote anapokwenda.',
                'is_featured': True,
                'spec': 'Sizes 40 - 45 • Premium Quality'
            },
            {
                'name': 'Adidas Yeezy Boost 350 V2 "Onyx"',
                'category': cat_objs['viatu-sneakers'],
                'price': 195000,
                'discount_price': 165000,
                'stock': 18,
                'description': 'Viatu vyepesi na vyenye soli laini ya Boost inayopunguza uchovu wa miguu. Mteja akitembea navyo, hupata faraja ya juu kutwa nzima.',
                'is_featured': True,
                'spec': 'Boost Cushioning • Sizes 39 - 45'
            },
            {
                'name': 'Nike Air Force 1 \'07 Triple White',
                'category': cat_objs['viatu-sneakers'],
                'price': 130000,
                'discount_price': 110000,
                'stock': 25,
                'description': 'Sneakers za kitamaduni za rangi nyeupe zenye ngozi imara na muundo wa kudumu. Mteja akizivaa na nguo yoyote, hupendeza bila usumbufu.',
                'is_featured': False,
                'spec': 'Triple White • Original Silhouette'
            },
            {
                'name': 'Viatu vya Ngozi vya Chelsea Boots (Brown)',
                'category': cat_objs['viatu-sneakers'],
                'price': 175000,
                'discount_price': 145000,
                'stock': 10,
                'description': 'Viatu vya ngozi halisi ya ng\'ombe vyenye soli imara ya kudumu miaka mingi. Mteja akivivaa na suruali ya jeans au suti, hung\'aa kiungwana.',
                'is_featured': False,
                'spec': 'Genuine Leather • Handcrafted'
            },
            # Nguo & Mitindo
            {
                'name': 'Shati la Pamba la Linen (Summer Casual)',
                'category': cat_objs['nguo-mitindo'],
                'price': 55000,
                'discount_price': 45000,
                'stock': 30,
                'description': 'Shati jepesi lililotengenezwa kwa kitambaa cha asili cha linen kisichozuia upepo. Mteja akilivaa wakati wa joto, hubaki mwenye utulivu na unadhifu.',
                'is_featured': True,
                'spec': '100% Pure Linen • Rangi Zote'
            },
            {
                'name': 'Suti ya Kisasa ya Slim Fit (Italian Navy Blue)',
                'category': cat_objs['nguo-mitindo'],
                'price': 350000,
                'discount_price': 280000,
                'stock': 7,
                'description': 'Suti ya kisasa ya vipande viwili yenye mshono wa kiitaliano na heshima kubwa. Mteja akiingia kwenye mkutano au harusi, huheshimika mara moja.',
                'is_featured': True,
                'spec': 'Slim Fit • Wool Blend • Jacket + Trouser'
            },
            # Saa & Vifaa Vidogo
            {
                'name': 'Smart Watch Ultra 2 (Amoled + GPS)',
                'category': cat_objs['saa-vifaa-vidogo'],
                'price': 240000,
                'discount_price': 190000,
                'stock': 16,
                'description': 'Saa janja yenye skrini ya kung\'aa ya AMOLED, ufuatiliaji wa mapigo ya moyo, na uwezo wa kupokea simu. Mteja akitembea nayo, huona taarifa zote mkononi.',
                'is_featured': True,
                'spec': 'AMOLED Display • 5 Days Battery'
            },
            {
                'name': 'Saa ya Kifahari ya Ngozi (Curren Chronograph)',
                'category': cat_objs['saa-vifaa-vidogo'],
                'price': 95000,
                'discount_price': 75000,
                'stock': 22,
                'description': 'Saa ya chuma cha pua na mkanda wa ngozi ya hudhurungi yenye mishale inayofanya kazi. Mteja akivaa saa hii, huongeza mvuto wa kipekee mkononi.',
                'is_featured': False,
                'spec': 'Water Resistant 3ATM • Chrono Working'
            },
        ]

        for p in product_list:
            img = generate_product_image(
                p['name'],
                p['spec'],
                p['category'].name,
                bg_color=(20, 24, 33),
                accent_color=(255, 221, 0)
            )
            Product.objects.create(
                store=store,
                category=p['category'],
                name=p['name'],
                price=p['price'],
                discount_price=p['discount_price'],
                stock=p['stock'],
                description=p['description'],
                is_featured=p['is_featured'],
                is_active=True,
                main_image=img
            )

        self.stdout.write(self.style.SUCCESS(f"✓ Bidhaa {len(product_list)} zimewekwa kwa duka la 'jumanne'."))
        self.stdout.write(self.style.SUCCESS("✓ Data zote za duka la jumanne zimekamilika vizuri!"))
