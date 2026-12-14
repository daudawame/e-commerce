from django.conf import settings

from learning.models import TrainingBooking

from .cart import Cart
from .dashboard_data import dashboard_links
from .models import (
    BulkEnquiry,
    BusinessInfo,
    ContactMessage,
    Order,
    Product,
    ProductReview,
    Testimonial,
)


def cart(request):
    """Make the cart item count available to every template."""
    current_cart = Cart(request)
    return {
        'cart_item_count': len(current_cart),
        'cart_subtotal': current_cart.get_subtotal(),
    }


def site(request):
    """Shared business details and small account counters for public pages."""
    business = BusinessInfo.objects.first()
    phone = business.phone if business and business.phone else '0999 324 743'
    location = (
        business.location
        if business and business.location
        else 'Dwangwa Trading Centre, Malawi'
    )
    whatsapp_url = (
        business.whatsapp_url
        if business
        else getattr(settings, 'BUSINESS_WHATSAPP_URL', 'https://wa.me/265999324743')
    )
    unread_notifications = 0
    if getattr(request, 'user', None) and request.user.is_authenticated:
        unread_notifications = request.user.notifications.filter(is_read=False).count()
    compare_ids = request.session.get('compare', [])
    return {
        'business': business,
        'business_phone': phone,
        'business_location': location,
        'business_whatsapp_url': whatsapp_url,
        'unread_notifications': unread_notifications,
        'compare_count': len(compare_ids),
    }


PAGE_TITLES = {
    'admin:index': 'Dashboard',
    'admin-sales-overview': 'Sales overview',
    'admin-inventory': 'Inventory management',
    'admin-customers': 'Customers',
    'admin-reports': 'Reports and analytics',
    'admin-settings': 'Settings',
    'admin-search': 'Search',
    'admin-export-orders': 'Orders export',
    'admin-export-products': 'Products export',
    'admin:store_order_changelist': 'Order management',
    'admin:store_product_changelist': 'Product management',
    'admin:store_category_changelist': 'Categories',
    'admin:store_promotion_changelist': 'Promotions',
    'admin:store_deliveryarea_changelist': 'Delivery areas',
    'admin:store_bulkenquiry_changelist': 'Bulk enquiries',
    'admin:store_wishlistitem_changelist': 'Wishlists',
    'admin:store_productreview_changelist': 'Product reviews',
    'admin:store_testimonial_changelist': 'Testimonials',
    'admin:store_newslettersubscriber_changelist': 'Newsletter subscribers',
    'admin:store_newslettermessage_changelist': 'Business updates',
    'admin:store_businessinfo_changelist': 'Business information',
    'admin:videos_video_changelist': 'Video management',
    'admin:gallery_galleryimage_changelist': 'Gallery management',
    'admin:store_contactmessage_changelist': 'Messages',
    'admin-learning-overview': 'Learning overview',
    'admin-learning-bookings': 'Booking management',
    'admin-learning-reports': 'Learning reports',
    'admin-learning-notifications': 'Learning notifications',
    'admin-learning-bookings-export': 'Bookings export',
    'admin:learning_learningmaterial_changelist': 'Learning materials',
    'admin:learning_learningmaterial_add': 'Add learning material',
    'admin:learning_tutorial_changelist': 'Tutorials',
    'admin:learning_tutorial_add': 'Add tutorial',
    'admin:learning_trainingprogramme_changelist': 'Training programmes',
    'admin:learning_trainingsession_changelist': 'Training sessions',
    'admin:learning_trainingbooking_changelist': 'Booking records',
    'admin:learning_learningsettings_changelist': 'Learning settings',
    'admin:learning_trainingnotification_changelist': 'Learning notifications',
}


def admin_context(request):
    """Shared sidebar/topbar context for every staff dashboard page."""
    user = getattr(request, 'user', None)
    if not (user and user.is_authenticated and user.is_staff):
        return {}
    if not request.path.startswith('/admin/'):
        return {}

    match = getattr(request, 'resolver_match', None)
    url_name = getattr(match, 'view_name', '') or getattr(match, 'url_name', '') or ''
    return {
        'admin_links': dashboard_links(),
        'admin_page_title': PAGE_TITLES.get(url_name, 'Administration'),
        'admin_pending_orders': Order.objects.filter(status='pending').count(),
        'admin_low_stock_count': Product.objects.filter(is_active=True, stock__lte=5).count(),
        'admin_unread_messages': ContactMessage.objects.filter(is_read=False).count(),
        'admin_counts': {
            'bulk': BulkEnquiry.objects.filter(status='new').count(),
            'reviews': ProductReview.objects.filter(is_approved=False).count(),
            'testimonials': Testimonial.objects.filter(is_approved=False).count(),
            'pending_bookings': TrainingBooking.objects.filter(status='pending').count(),
        },
    }
