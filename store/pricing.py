"""Helpers for loading server-calculated prices without per-card queries."""

from django.utils import timezone

from .models import Promotion


def attach_pricing(products):
    """Attach the active promotion and effective price to each product.

    Templates can then use ``product.display_price`` without triggering a
    database query for every card on a listing page.
    """
    products = list(products)
    if not products:
        return products

    now = timezone.now()
    promotions = list(
        Promotion.objects.filter(
            is_active=True,
            starts_at__lte=now,
            ends_at__gte=now,
        ).prefetch_related('promotion_products')
    )
    promotions.sort(key=lambda promotion: (promotion.ends_at, promotion.pk), reverse=True)

    resolved = {}
    for promotion in promotions:
        links = {
            link.product_id: link for link in promotion.promotion_products.all()
        }
        for product in products:
            if product.pk in resolved:
                continue
            link = links.get(product.pk)
            if not link:
                continue
            resolved[product.pk] = (
                promotion,
                promotion.price_for(product, link=link, at=now),
            )

    for product in products:
        promotion, price = resolved.get(
            product.pk,
            (None, product.price),
        )
        product._active_promotion = promotion
        product._effective_price = price
    return products
