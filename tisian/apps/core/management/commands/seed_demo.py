from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.food.models import MenuCategory, MenuItem, Restaurant
from apps.rides.models import DriverProfile

DEMO_PASSWORD = 'tisian123'

# item tuple: (name, price, description, photo in static/img/demo/)
RESTAURANTS = [
    {
        'phone': '0713000001',
        'owner': 'Asha Mwinyi',
        'name': 'Mama Asha Kitchen',
        'region': 'Dar es Salaam',
        'address': 'Sinza Mori, near Kibo',
        'description': 'Home-style Tanzanian cooking, made fresh every day.',
        'delivery_fee': 2000,
        'prep_time': 30,
        'lat': -6.7817,
        'lng': 39.2336,
        'image': 'mama-asha.jpg',
        'menu': {
            'Home Cooking': [
                ('Rice & Beans', 4500, 'Coconut bean stew with steamed rice', 'wali-maharage.jpg'),
                ('Ugali & Fried Fish', 7000, 'Fried tilapia with ugali and greens', 'ugali-fish.jpg'),
                ('Goat Pilau', 8000, 'Spiced goat pilau with kachumbari', 'pilau.jpg'),
                ('Coconut Greens', 5000, 'Amaranth cooked in coconut milk', 'mchicha.jpg'),
            ],
            'Drinks': [
                ('Mango Juice', 2500, 'Fresh mango, no added sugar', 'mango-juice.jpg'),
                ('Cold Soda', 1500, 'Chilled soft drink', 'soda.jpg'),
                ('Bottled Water', 1000, '', 'water.jpg'),
            ],
        },
    },
    {
        'phone': '0713000002',
        'owner': 'Bella Joseph',
        'name': 'Bella Pizza',
        'region': 'Dar es Salaam',
        'address': 'Mikocheni B, opposite Shoppers',
        'description': 'Wood-fired pizza baked after you order.',
        'delivery_fee': 3000,
        'prep_time': 40,
        'lat': -6.7579,
        'lng': 39.2748,
        'image': 'bella-pizza.jpg',
        'menu': {
            'Pizza': [
                ('Margherita', 12000, 'Tomato, mozzarella and basil', 'margherita.jpg'),
                ('Pepperoni', 15000, 'Pepperoni and mozzarella', 'pepperoni.jpg'),
                ('BBQ Chicken', 16000, 'BBQ chicken, onion and green pepper', 'bbq-chicken.jpg'),
            ],
            'Sides': [
                ('Chips', 4000, 'Crispy fries', 'chips.jpg'),
                ('Garlic Bread', 3500, 'Baguette with garlic butter', 'garlic-bread.jpg'),
            ],
            'Drinks': [
                ('Passion Juice', 3000, 'Fresh passion fruit', 'passion-juice.jpg'),
                ('Cold Soda', 1500, 'Chilled soft drink', 'soda.jpg'),
            ],
        },
    },
    {
        'phone': '0713000003',
        'owner': 'Salim Ali',
        'name': 'Zanzibar Spice',
        'region': 'Zanzibar',
        'address': 'Stone Town, Forodhani',
        'description': 'Zanzibar flavours: urojo, seafood pilau and fresh ginger.',
        'delivery_fee': 2500,
        'prep_time': 35,
        'lat': -6.1600,
        'lng': 39.1920,
        'image': 'zanzibar-spice.jpg',
        'menu': {
            'Zanzibar Delights': [
                ('Seafood Pilau', 10000, 'Prawn and fish pilau', 'pilau-bahari.jpg'),
                ('Urojo', 5000, 'Zanzibar mix soup with all the toppings', 'urojo.jpg'),
                ('Viazi Karai', 4000, 'Golden potato fritters', 'viazi-karai.jpg'),
            ],
            'Drinks': [
                ('Ginger Tea', 2000, 'Fresh ginger brew', 'ginger.jpg'),
                ('Tamarind Juice', 2500, 'Sweet and sour tamarind juice', 'tamarind-juice.jpg'),
            ],
        },
    },
    {
        'phone': '0713000004',
        'owner': 'Juma Mussa',
        'name': 'Nyama Choma Hub',
        'region': 'Dar es Salaam',
        'address': 'Kariakoo, Msimbazi',
        'description': 'Fresh goat and chicken off the grill every evening.',
        'delivery_fee': 2000,
        'prep_time': 45,
        'lat': -6.8180,
        'lng': 39.2700,
        'image': 'nyama-choma.jpg',
        'menu': {
            'Nyama Choma': [
                ('Half Kilo Goat', 15000, 'Charcoal-grilled goat', 'nyama-choma.jpg'),
                ('One Kilo Goat', 28000, 'Charcoal-grilled goat', 'nyama-choma.jpg'),
                ('Grilled Chicken', 12000, 'Whole roast chicken', 'kuku-choma.jpg'),
            ],
            'Sides': [
                ('Ugali', 1500, '', 'ugali.jpg'),
                ('Kachumbari', 2000, 'Tomato and onion salad', 'kachumbari.jpg'),
            ],
        },
    },
]

DRIVERS = [
    {
        'phone': '0713000009',
        'name': 'Baraka John',
        'vehicle_type': 'car',
        'vehicle_model': 'Toyota Noah',
        'plate_number': 'T 456 ABC',
        'color': 'White',
        'seats': 6,
    },
    {
        'phone': '0713000010',
        'name': 'Juma Said',
        'vehicle_type': 'bodaboda',
        'vehicle_model': 'Honda CG 125',
        'plate_number': 'MC 789 XY',
        'color': 'Red',
        'seats': 1,
    },
]


def attach_photo(instance, field_name, filename):
    """Attach a demo photo once; never overwrite what the owner uploaded."""
    if getattr(instance, field_name) or not filename:
        return
    path = settings.BASE_DIR / 'static' / 'img' / 'demo' / filename
    if not path.exists():
        return
    with open(path, 'rb') as fh:
        getattr(instance, field_name).save(filename, File(fh), save=True)


class Command(BaseCommand):
    help = 'Seed demo restaurants, menus and drivers for Tisian.'

    @transaction.atomic
    def handle(self, *args, **options):
        for spec in RESTAURANTS:
            user, _ = User.objects.get_or_create(
                phone=spec['phone'],
                defaults={
                    'username': spec['phone'],
                    'first_name': spec['owner'].split()[0],
                    'last_name': ' '.join(spec['owner'].split()[1:]),
                    'role': User.Role.VENDOR,
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.role = User.Role.VENDOR
            user.save()

            restaurant, _ = Restaurant.objects.update_or_create(
                owner=user,
                defaults={
                    'name': spec['name'],
                    'region': spec['region'],
                    'address': spec['address'],
                    'description': spec['description'],
                    'phone': spec['phone'],
                    'delivery_fee': spec['delivery_fee'],
                    'prep_time': spec['prep_time'],
                    'lat': spec['lat'],
                    'lng': spec['lng'],
                },
            )
            attach_photo(restaurant, 'image', spec.get('image'))

            restaurant.categories.exclude(name__in=list(spec['menu'])).delete()

            for cat_name, items in spec['menu'].items():
                category, _ = MenuCategory.objects.update_or_create(
                    restaurant=restaurant, name=cat_name,
                )
                for name, price, description, photo in items:
                    item, _ = MenuItem.objects.update_or_create(
                        category=category,
                        name=name,
                        defaults={'price': price, 'description': description},
                    )
                    attach_photo(item, 'image', photo)
            self.stdout.write(f'Restaurant ready: {restaurant.name}')

        for spec in DRIVERS:
            user, _ = User.objects.get_or_create(
                phone=spec['phone'],
                defaults={
                    'username': spec['phone'],
                    'first_name': spec['name'].split()[0],
                    'last_name': ' '.join(spec['name'].split()[1:]),
                    'role': User.Role.DRIVER,
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.role = User.Role.DRIVER
            user.save()
            DriverProfile.objects.update_or_create(
                user=user,
                defaults={
                    'vehicle_type': spec['vehicle_type'],
                    'vehicle_model': spec['vehicle_model'],
                    'plate_number': spec['plate_number'],
                    'color': spec['color'],
                    'seats': spec['seats'],
                    'is_online': True,
                },
            )
            self.stdout.write(f'Driver ready: {spec["name"]} ({spec["vehicle_model"]})')

        self.stdout.write(self.style.SUCCESS(
            f'Demo data ready. Password for all demo accounts: {DEMO_PASSWORD}'
        ))
