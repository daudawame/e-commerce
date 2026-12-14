from .models import Product


class Cart:
    """A session-based cart that never trusts prices stored in the session."""

    SESSION_KEY = 'cart'

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(self.SESSION_KEY)
        if cart is None:
            cart = self.session[self.SESSION_KEY] = {}
        self.cart = cart

    def _save(self):
        self.session[self.SESSION_KEY] = self.cart
        self.session.modified = True

    def add(self, product, quantity=1, override=False):
        """Add a product, respecting the available stock."""
        product_id = str(product.id)
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            quantity = 1
        quantity = max(1, quantity)

        if product.stock <= 0:
            return False

        entry = self.cart.setdefault(product_id, {'quantity': 0})
        # Old carts may contain a price. Remove it so it can never be used.
        entry.pop('price', None)
        current = int(entry.get('quantity', 0))
        new_quantity = quantity if override else current + quantity
        entry['quantity'] = min(new_quantity, product.stock)
        self._save()
        return True

    def remove(self, product_id):
        product_id = str(product_id)
        if product_id in self.cart:
            del self.cart[product_id]
            self._save()

    def clear(self):
        self.cart = {}
        self.session[self.SESSION_KEY] = {}
        self.session.modified = True

    def __iter__(self):
        product_ids = list(self.cart.keys())
        products = Product.objects.filter(id__in=product_ids).select_related('category')
        products_by_id = {str(product.id): product for product in products}

        stale_ids = [pid for pid in product_ids if pid not in products_by_id]
        if stale_ids:
            for pid in stale_ids:
                self.cart.pop(pid, None)
            self._save()

        for product_id in product_ids:
            product = products_by_id.get(product_id)
            if not product:
                continue
            entry = self.cart[product_id].copy()
            entry.pop('price', None)
            entry['product'] = product
            entry['price'] = product.effective_price()
            entry['quantity'] = min(
                max(1, int(entry.get('quantity', 1))),
                max(1, product.stock),
            )
            entry['total_price'] = entry['price'] * entry['quantity']
            yield entry

    def __len__(self):
        return sum(int(item.get('quantity', 0)) for item in self.cart.values())

    def get_subtotal(self):
        return sum((item['total_price'] for item in self), 0)
