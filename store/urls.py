from django.urls import path

from . import views

app_name = 'store'

urlpatterns = [
    path('', views.home, name='home'),
    path('shop/', views.shop, name='shop'),
    path('offers/', views.offers, name='offers'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('product/<int:product_id>/review/', views.product_review, name='product_review'),

    path('cart/', views.cart_detail, name='cart'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('checkout/', views.checkout, name='checkout'),
    path('order/success/', views.order_success, name='order_success'),
    path('track-order/', views.track_order, name='track_order'),

    path('account/register/', views.register, name='register'),
    path('account/login/', views.customer_login, name='login'),
    path('account/logout/', views.customer_logout, name='logout'),
    path('account/', views.profile, name='profile'),
    path('account/password/', views.change_password, name='change_password'),
    path('account/orders/', views.order_history, name='order_history'),
    path('account/orders/<str:reference>/', views.order_detail, name='order_detail'),
    path('account/notifications/', views.notifications, name='notifications'),
    path(
        'account/notifications/<int:notification_id>/read/',
        views.notification_read,
        name='notification_read',
    ),
    path('account/addresses/add/', views.address_create, name='address_create'),
    path(
        'account/addresses/<int:address_id>/edit/',
        views.address_update,
        name='address_update',
    ),
    path(
        'account/addresses/<int:address_id>/delete/',
        views.address_delete,
        name='address_delete',
    ),

    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/add/<int:product_id>/', views.wishlist_add, name='wishlist_add'),
    path(
        'wishlist/remove/<int:product_id>/',
        views.wishlist_remove,
        name='wishlist_remove',
    ),
    path(
        'wishlist/move/<int:product_id>/',
        views.wishlist_to_cart,
        name='wishlist_to_cart',
    ),

    path('compare/', views.compare, name='compare'),
    path('compare/add/<int:product_id>/', views.compare_add, name='compare_add'),
    path(
        'compare/remove/<int:product_id>/',
        views.compare_remove,
        name='compare_remove',
    ),
    path('compare/clear/', views.compare_clear, name='compare_clear'),

    path('bulk-order/', views.bulk_enquiry, name='bulk_enquiry'),
    path('delivery/', views.delivery_info, name='delivery_info'),
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
    path('updates/', views.newsletter_list, name='updates'),
    path('updates/', views.newsletter_list, name='newsletter_list'),
    path('updates/<slug:slug>/', views.newsletter_detail, name='newsletter_detail'),

    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('contact/', views.contact, name='contact'),
]
