from .models import MenuItem


class Cart:
    KEY = 'tisian_cart'

    def __init__(self, request):
        self.session = request.session
        data = self.session.get(self.KEY)
        if not data or 'items' not in data:
            data = {'restaurant': None, 'items': {}}
        self.data = data

    def _save(self):
        self.session[self.KEY] = self.data
        self.session.modified = True

    @property
    def restaurant_id(self):
        return self.data.get('restaurant')

    @property
    def restaurant(self):
        from .models import Restaurant
        rid = self.restaurant_id
        return Restaurant.objects.filter(pk=rid).first() if rid else None

    def add(self, item, qty=1):
        rid = item.category.restaurant_id
        if self.restaurant_id != rid:
            self.data = {'restaurant': rid, 'items': {}}
        key = str(item.pk)
        current = self.data['items'].get(key, 0)
        self.data['items'][key] = min(current + max(1, int(qty)), 20)
        self._save()

    def set_quantity(self, item_id, qty):
        key = str(item_id)
        if key not in self.data['items']:
            return
        qty = int(qty)
        if qty <= 0:
            self.data['items'].pop(key, None)
        else:
            self.data['items'][key] = min(qty, 20)
        if not self.data['items']:
            self.data['restaurant'] = None
        self._save()

    def remove(self, item_id):
        self.data['items'].pop(str(item_id), None)
        if not self.data['items']:
            self.data = {'restaurant': None, 'items': {}}
        self._save()

    def clear(self):
        self.session.pop(self.KEY, None)
        self.session.modified = True
        self.data = {'restaurant': None, 'items': {}}

    def lines(self):
        ids = [int(k) for k in self.data['items'].keys()]
        items = MenuItem.objects.select_related('category').filter(pk__in=ids)
        result = []
        for item in items:
            qty = self.data['items'].get(str(item.pk), 0)
            if qty:
                result.append({'item': item, 'qty': qty, 'total': item.price * qty})
        result.sort(key=lambda line: line['item'].name)
        return result

    def count(self):
        return sum(self.data['items'].values())

    def subtotal(self):
        return sum(line['total'] for line in self.lines())

    def total(self):
        restaurant = self.restaurant
        fee = restaurant.delivery_fee if restaurant else 0
        return self.subtotal() + fee
