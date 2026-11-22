from decimal import Decimal

from apps.products.models import Product


class Cart:
    def __init__(self, request, store_id):
        self.session = request.session
        self.store_id = str(store_id)
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        if self.store_id not in cart:
            cart[self.store_id] = {}
        self.cart = cart[self.store_id]

    def add(self, product, quantity=1, override_quantity=False):
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {
                'quantity': 0,
                'price': str(product.final_price),
                'name': product.name,
                'image_url': product.main_image.url if product.main_image else '',
            }

        if override_quantity:
            self.cart[product_id]['quantity'] = quantity
        else:
            self.cart[product_id]['quantity'] += quantity

        if self.cart[product_id]['quantity'] <= 0:
            self.remove(product)
        else:
            self.save()

    def remove(self, product):
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def save(self):
        self.session.modified = True

    def __iter__(self):
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        cart = self.cart.copy()

        for product in products:
            cart[str(product.id)]['product'] = product

        for item in cart.values():
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            yield item

    def __len__(self):
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def clear(self):
        cart = self.session.get('cart', {})
        if self.store_id in cart:
            del cart[self.store_id]
            self.session.modified = True
