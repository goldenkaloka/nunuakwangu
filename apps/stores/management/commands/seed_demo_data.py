import io

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from apps.orders.models import Order, OrderItem
from apps.products.models import Category, Product
from apps.stores.demo_images import DEMO_PRODUCT_IMAGES, load_demo_image
from apps.stores.models import Banner, Store

User = get_user_model()

DEMO_IMAGES = DEMO_PRODUCT_IMAGES['juma-fashions']

def create_placeholder_image(text, size=(600, 600), bg_color=(15, 23, 42), text_color=(255, 255, 255)):
    image = Image.new('RGB', size, color=bg_color)
    draw = ImageDraw.Draw(image)
    # Simple centered text
    draw.text((size[0]//4, size[1]//2 - 20), text, fill=text_color)
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=85)
    return ContentFile(buffer.getvalue(), name=f"{text.lower().replace(' ', '_')}.jpg")

class Command(BaseCommand):
    help = 'Seeds realistic demo data for testing Nunua Kwangu'

    def handle(self, *args, **options):
        self.stdout.write("Seeding Nunua Kwangu Demo Data...")

        # 1. Superuser
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_superuser('admin', 'admin@nunuakwangu.com', 'admin123')
            admin_user.is_seller = False
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("✓ Superuser 'admin' created (password: admin123)"))

        # 2. Seller User
        seller, created = User.objects.get_or_create(
            username='juma',
            defaults={
                'email': 'juma@example.com',
                'phone_number': '0712345678',
                'is_seller': True,
                'first_name': 'Juma',
                'last_name': 'Bakari',
            }
        )
        if created:
            seller.set_password('juma123')
            seller.save()
            self.stdout.write(self.style.SUCCESS("✓ Seller 'juma' created (password: juma123)"))

        # 3. Store
        store, _ = Store.objects.get_or_create(
            owner=seller,
            defaults={
                'name': 'Juma Fashions & Lifestyle',
                'slug': 'juma-fashions',
                'bio': 'Nguo za kisasa, viatu & vifaa vya kijanja. Tunatuma mikoa yote ya Tanzania na Zanzibar! 🇹🇿📦',
                'location': 'Kariakoo, Dar es Salaam',
                'whatsapp_number': '255712345678',
                'instagram_handle': '@juma_fashions',
                'tiktok_handle': '@jumafashions_tz',
                'theme_color': '#16A34A',
                'lipa_namba_type': 'M-Pesa Till',
                'lipa_namba_number': '5432100',
                'lipa_namba_name': 'JUMA FASHIONS TILL',
                'is_verified': True,
                'views_count': 142,
            }
        )

        # 4. Categories
        cat_shoes, _ = Category.objects.get_or_create(store=store, name='Viatu & Sneakers')
        cat_clothes, _ = Category.objects.get_or_create(store=store, name='Nguo & Mashati')
        cat_accessories, _ = Category.objects.get_or_create(store=store, name='Vifaa & Watches')

        # 5. Products
        p1, _ = Product.objects.get_or_create(
            store=store,
            name='Air Jordan 4 Retro Black Cat',
            defaults={
                'category': cat_shoes,
                'price': 85000,
                'discount_price': 70000,
                'stock': 12,
                'description': 'Sneakers kali za kijanja, high quality guaranteed. Size 40 hadi 45 zinapatikana.',
                'is_featured': True,
                'is_active': True,
                'main_image': load_demo_image(DEMO_IMAGES['air-jordan-4-retro-black-cat'])
            }
        )

        p2, _ = Product.objects.get_or_create(
            store=store,
            name='Summer Linen Casual Shirt',
            defaults={
                'category': cat_clothes,
                'price': 35000,
                'discount_price': 30000,
                'stock': 25,
                'description': 'Mashati ya linen mepesi na ya kuvutia kwa ajili ya hali ya hewa ya joto. Rangi: White, Beige, Sky Blue.',
                'is_featured': True,
                'is_active': True,
                'main_image': load_demo_image(DEMO_IMAGES['summer-linen-casual-shirt'])
            }
        )

        p3, _ = Product.objects.get_or_create(
            store=store,
            name='Smart Watch Ultra Series 9',
            defaults={
                'category': cat_accessories,
                'price': 65000,
                'discount_price': 55000,
                'stock': 8,
                'description': 'Saa ya kidigitali yenye Bluetooth call, wireless charging, na kupima mapigo ya moyo na mazoezi.',
                'is_featured': False,
                'is_active': True,
                'main_image': load_demo_image(DEMO_IMAGES['smart-watch-ultra-series-9'])
            }
        )

        p4, _ = Product.objects.get_or_create(
            store=store,
            name='Classic Leather Wallet & Belt Combo',
            defaults={
                'category': cat_accessories,
                'price': 40000,
                'stock': 18,
                'description': 'Seti ya pochi ya ngozi na mkanda imara wa kiume, nzuri kwa zawadi au matumizi binafsi.',
                'is_featured': False,
                'is_active': True,
                'main_image': load_demo_image(DEMO_IMAGES['classic-leather-wallet-belt-combo'])
            }
        )

        # 6. Promo Banner
        Banner.objects.get_or_create(
            store=store,
            title='OFA YA WIKI HII - PUNGUZO LA HADI 30%!',
            defaults={
                'subtitle': 'Bofya hapa ujipatie Sneakers za kijanja kwa bei ya ofa leo!',
                'product': p1,
                'cta_text': 'Pata Ofa Sasa',
                'is_active': True,
                'display_order': 1,
                'image': create_placeholder_image('OFA YA WIKI - 30% OFF', (1200, 600), (14, 116, 144), (255, 255, 255))
            }
        )

        # 7. Sample Orders
        if not store.orders.exists():
            order1 = Order.objects.create(
                store=store,
                order_number='NK-DEMO1',
                customer_name='Amina Said',
                customer_phone='0755123456',
                delivery_region='Dar es Salaam',
                delivery_address='Masaki, Chole Road, Plot 12',
                total_amount=70000,
                status='confirmed',
                payment_method='mobile_money',
                payment_status='paid',
                notes='Nipigie kabla hamjafika tafadhali',
            )
            OrderItem.objects.create(
                order=order1,
                product=p1,
                product_name=p1.name,
                unit_price=70000,
                quantity=1,
                subtotal=70000,
            )

            order2 = Order.objects.create(
                store=store,
                order_number='NK-DEMO2',
                customer_name='Baraka Mushi',
                customer_phone='0767890123',
                delivery_region='Arusha',
                delivery_address='Kijenge, karibu na Impala Hotel',
                total_amount=60000,
                status='pending',
                payment_method='whatsapp',
                payment_status='unpaid',
                notes='Tuma mzigo na basi la BM Coach',
            )
            OrderItem.objects.create(
                order=order2,
                product=p2,
                product_name=p2.name,
                unit_price=30000,
                quantity=2,
                subtotal=60000,
            )

            self.stdout.write(self.style.SUCCESS("✓ Sample demo orders created"))

        self.stdout.write(self.style.SUCCESS("✨ Successfully seeded Nunua Kwangu with store @juma-fashions!"))
