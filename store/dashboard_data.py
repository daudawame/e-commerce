"""Database queries shared by the custom Malandula admin dashboard.

Everything shown on the dashboard is derived from live SQLite records: orders,
order items, products, messages, user accounts and published content.  No
figures are hard-coded.
"""

from collections import OrderedDict
from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import F, Q, Sum
from django.urls import reverse
from django.utils import timezone

from gallery.models import GalleryImage
from learning.dashboard_data import (
    learning_dashboard_links,
    learning_dashboard_stats,
)
from learning.models import Article
from store.models import (
    BulkEnquiry,
    ContactMessage,
    DeliveryArea,
    NewsletterMessage,
    NewsletterSubscriber,
    Order,
    OrderItem,
    Product,
    ProductReview,
    Promotion,
    Testimonial,
)
from videos.models import Video

RECOGNISED_STATUSES = ('pending', 'confirmed', 'processing', 'delivered')
LOW_STOCK_LIMIT = 5


def zero():
    return Decimal('0.00')


def money(value):
    """Return a plain Decimal, never None, for template/currency helpers."""
    if value in (None, ''):
        return zero()
    try:
        return Decimal(value)
    except (TypeError, ValueError):
        return zero()


def dashboard_links():
    """Reverse all dashboard navigation targets in one reusable place."""
    links = {
        'dashboard': reverse('admin:index'),
        'sales': reverse('admin-sales-overview'),
        'orders': reverse('admin:store_order_changelist'),
        'inventory': reverse('admin-inventory'),
        'products': reverse('admin:store_product_changelist'),
        'categories': reverse('admin:store_category_changelist'),
        'customers': reverse('admin-customers'),
        'promotions': reverse('admin:store_promotion_changelist'),
        'delivery_areas': reverse('admin:store_deliveryarea_changelist'),
        'bulk_enquiries': reverse('admin:store_bulkenquiry_changelist'),
        'wishlists': reverse('admin:store_wishlistitem_changelist'),
        'reviews': reverse('admin:store_productreview_changelist'),
        'testimonials': reverse('admin:store_testimonial_changelist'),
        'subscribers': reverse('admin:store_newslettersubscriber_changelist'),
        'updates': reverse('admin:store_newslettermessage_changelist'),
        'business_info': reverse('admin:store_businessinfo_changelist'),
        'videos': reverse('admin:videos_video_changelist'),
        'add_video': reverse('admin:videos_video_add'),
        'gallery': reverse('admin:gallery_galleryimage_changelist'),
        'reports': reverse('admin-reports'),
        'messages': reverse('admin:store_contactmessage_changelist'),
        'settings': reverse('admin-settings'),
        'logout': reverse('admin:logout'),
        'shop': reverse('store:shop'),
        'add_product': reverse('admin:store_product_add'),
        'search': reverse('admin-search'),
        'export_orders': reverse('admin-export-orders'),
        'export_products': reverse('admin-export-products'),
        'password_change': reverse('admin:password_change'),
    }
    links.update(learning_dashboard_links())
    return links


def _series(orders, keys, key_for_order, label_for_key):
    """Bucket orders into an ordered list of {label, total, count} points."""
    totals = OrderedDict((key, zero()) for key in keys)
    counts = OrderedDict((key, 0) for key in keys)
    for order in orders:
        key = key_for_order(order)
        if key in totals:
            totals[key] += money(order['total'])
            counts[key] += 1
    return [
        {
            'label': label_for_key(key),
            'total': totals[key],
            'count': counts[key],
        }
        for key in keys
    ]


def _status_counts(orders):
    counts = {'pending': 0, 'processing': 0, 'completed': 0, 'cancelled': 0}
    for order in orders:
        status = order['status']
        if status == 'pending':
            counts['pending'] += 1
        elif status in ('confirmed', 'processing'):
            counts['processing'] += 1
        elif status == 'delivered':
            counts['completed'] += 1
        elif status == 'cancelled':
            counts['cancelled'] += 1
    return counts


def _chart_point(point):
    return {
        'label': point['label'],
        'value': round(float(point['total']), 2),
        'orders': point['count'],
    }


def build_dashboard_data():
    """Assemble every statistic and dataset used by the admin dashboard."""
    now = timezone.localtime()
    today = now.date()
    month_start = today.replace(day=1)

    all_orders = list(
        Order.objects.values(
            'created_at', 'total', 'status', 'full_name', 'phone', 'email',
        ).order_by('created_at')
    )
    recognised = [order for order in all_orders if order['status'] in RECOGNISED_STATUSES]

    # ---------- Headline figures ----------
    revenue = sum((money(order['total']) for order in recognised), zero())
    orders_today = sum(1 for order in all_orders if timezone.localtime(order['created_at']).date() == today)
    month_orders = [order for order in recognised if timezone.localtime(order['created_at']).date() >= month_start]
    monthly_revenue = sum((money(order['total']) for order in month_orders), zero())

    low_stock_qs = Product.objects.filter(is_active=True, stock__lte=LOW_STOCK_LIMIT).order_by('stock', 'name')
    low_stock_count = low_stock_qs.count()
    live_products = Product.objects.filter(is_active=True).count()
    total_products = Product.objects.count()
    unread_messages_qs = ContactMessage.objects.filter(is_read=False).order_by('-created_at')
    unread_messages = unread_messages_qs.count()
    pending_orders = Order.objects.filter(status='pending').count()

    # ---------- Sales series ----------
    hour_keys = list(range(24))
    sales_today = _series(
        [order for order in recognised if timezone.localtime(order['created_at']).date() == today],
        hour_keys,
        lambda order: timezone.localtime(order['created_at']).hour,
        lambda hour: f'{hour:02d}:00',
    )
    week_keys = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    sales_week = _series(
        [order for order in recognised if timezone.localtime(order['created_at']).date() >= week_keys[0]],
        week_keys,
        lambda order: timezone.localtime(order['created_at']).date(),
        lambda day: day.strftime('%a'),
    )
    month_keys = [today - timedelta(days=offset) for offset in range(29, -1, -1)]
    sales_month = _series(
        [order for order in recognised if timezone.localtime(order['created_at']).date() >= month_keys[0]],
        month_keys,
        lambda order: timezone.localtime(order['created_at']).date(),
        lambda day: day.strftime('%d'),
    )
    month_keys_12 = []
    year, month = today.year, today.month
    for _ in range(12):
        month_keys_12.append((year, month))
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    month_keys_12.reverse()
    sales_year = _series(
        recognised,
        month_keys_12,
        lambda order: (
            timezone.localtime(order['created_at']).year,
            timezone.localtime(order['created_at']).month,
        ),
        lambda key: datetime(key[0], key[1], 1).strftime('%b'),
    )

    peak_sale = max((point['total'] for point in sales_week), default=zero())
    for point in sales_week:
        point['percent'] = 0 if not peak_sale else max(5, int(point['total'] / peak_sale * 100))

    # ---------- Customers (derived from real order identities) ----------
    first_seen = {}
    for order in all_orders:
        key = (
            (order['email'] or '').strip().lower()
            or (order['phone'] or '').strip()
            or (order['full_name'] or '').strip().lower()
        )
        if not key:
            continue
        local_date = timezone.localtime(order['created_at']).date()
        if key not in first_seen or local_date < first_seen[key]:
            first_seen[key] = local_date
    total_customers = len(first_seen)
    new_customers = sum(1 for seen in first_seen.values() if seen >= month_start)
    recent_registrations = get_user_model().objects.order_by('-date_joined')[:5]

    # ---------- Inventory ----------
    active_products = Product.objects.filter(is_active=True)
    in_stock = active_products.filter(stock__gt=LOW_STOCK_LIMIT).count()
    low_stock = active_products.filter(stock__gt=0, stock__lte=LOW_STOCK_LIMIT).count()
    out_of_stock = active_products.filter(stock=0).count()

    # ---------- Best sellers ----------
    recognised_filter = Q(order_items__order__status__in=RECOGNISED_STATUSES)
    best_sellers_qs = (
        Product.objects.annotate(
            units_sold=Sum('order_items__quantity', filter=recognised_filter),
            sales_value=Sum(
                F('order_items__unit_price') * F('order_items__quantity'),
                filter=recognised_filter,
            ),
        )
        .filter(units_sold__gt=0)
        .order_by('-units_sold', 'name')[:5]
    )
    top_products = [
        {
            'name': product.name,
            'image': product.image_url,
            'units_sold': product.units_sold,
            'sales_value': money(product.sales_value),
            'stock': product.stock,
            'url': reverse('admin:store_product_change', args=[product.pk]),
        }
        for product in best_sellers_qs
    ]

    honey_filter = Q(order__status__in=RECOGNISED_STATUSES) & (
        Q(product__name__icontains='honey') | Q(product__category__name__icontains='honey')
    )
    honey_units = OrderItem.objects.filter(honey_filter).aggregate(total=Sum('quantity'))['total'] or 0

    # ---------- Status analytics ----------
    status_all = _status_counts(all_orders)
    status_today = _status_counts([
        order for order in all_orders
        if timezone.localtime(order['created_at']).date() == today
    ])
    status_month = _status_counts([
        order for order in all_orders
        if timezone.localtime(order['created_at']).date() >= month_start
    ])

    # ---------- Recent records ----------
    recent_orders = []
    for order in Order.objects.order_by('-created_at')[:8]:
        recent_orders.append({
            'reference': order.reference,
            'customer': order.full_name,
            'total': order.total,
            'status': order.get_status_display(),
            'status_key': order.status,
            'created': order.created_at,
            'url': reverse('admin:store_order_change', args=[order.pk]),
        })
    low_stock_items = [
        {
            'name': product.name,
            'stock': product.stock,
            'unit': product.unit,
            'url': reverse('admin:store_product_change', args=[product.pk]),
        }
        for product in low_stock_qs[:5]
    ]
    recent_messages = [
        {
            'name': message.name,
            'subject': message.subject,
            'created': message.created_at,
            'url': reverse('admin:store_contactmessage_change', args=[message.pk]),
        }
        for message in unread_messages_qs[:5]
    ]

    total_videos = Video.objects.count()
    published_videos = Video.objects.filter(is_published=True).count()
    featured_videos = Video.objects.filter(is_published=True, featured=True).count()

    chart_data = {
        'sales': {
            'today': [_chart_point(point) for point in sales_today],
            'week': [_chart_point(point) for point in sales_week],
            'month': [_chart_point(point) for point in sales_month],
            'year': [_chart_point(point) for point in sales_year],
        },
        'totals': {
            'today': float(sum((point['total'] for point in sales_today), zero())),
            'week': float(sum((point['total'] for point in sales_week), zero())),
            'month': float(sum((point['total'] for point in sales_month), zero())),
            'year': float(sum((point['total'] for point in sales_year), zero())),
        },
        'status': {
            'all': status_all,
            'today': status_today,
            'month': status_month,
        },
    }

    return {
        'today': today,
        'revenue': revenue,
        'total_orders': Order.objects.count(),
        'pending_orders': pending_orders,
        'orders_today': orders_today,
        'unread_messages': unread_messages,
        'live_products': live_products,
        'total_products': total_products,
        'low_stock_count': low_stock_count,
        'total_customers': total_customers,
        'new_customers': new_customers,
        'monthly_revenue': monthly_revenue,
        'best_seller': top_products[0] if top_products else None,
        'honey_units': honey_units,
        'total_videos': total_videos,
        'published_videos': published_videos,
        'featured_videos': featured_videos,
        'in_stock': in_stock,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
        'sales': sales_week,
        'sales_today': sales_today,
        'sales_week': sales_week,
        'sales_month': sales_month,
        'sales_year': sales_year,
        'peak_sale': peak_sale,
        'top_products': top_products,
        'status_all': status_all,
        'status_today': status_today,
        'status_month': status_month,
        'recent_orders': recent_orders,
        'low_stock_items': low_stock_items,
        'recent_messages': recent_messages,
        'recent_registrations': recent_registrations,
        'learning_stats': learning_dashboard_stats(),
        'content_counts': {
            'videos': Video.objects.filter(is_published=True).count(),
            'gallery': GalleryImage.objects.filter(is_published=True).count(),
            'articles': Article.objects.filter(is_published=True).count(),
        },
        'management_counts': {
            'live_promotions': Promotion.objects.filter(
                is_active=True,
                starts_at__lte=now,
                ends_at__gte=now,
            ).count(),
            'delivery_areas': DeliveryArea.objects.filter(is_active=True).count(),
            'new_bulk_enquiries': BulkEnquiry.objects.filter(status='new').count(),
            'pending_reviews': ProductReview.objects.filter(is_approved=False).count(),
            'pending_testimonials': Testimonial.objects.filter(is_approved=False).count(),
            'subscribers': NewsletterSubscriber.objects.filter(is_active=True).count(),
            'ready_updates': NewsletterMessage.objects.filter(status='ready').count(),
        },
        'chart_data': chart_data,
        'links': dashboard_links(),
    }
