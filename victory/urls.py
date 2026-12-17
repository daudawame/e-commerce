"""
URL configuration for the victory project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from django.views.static import serve

from learning import dashboard_views as learning_dashboard_views
from store import dashboard_views
from victory import views
from victory.diagnostics import diagnostics
from victory.sitemap import sitemaps

handler404 = 'victory.error_handlers.handler404'
handler500 = 'victory.error_handlers.handler500'

urlpatterns = [
    path('__diagnostics/', diagnostics, name='diagnostics'),
    path('favicon.ico', RedirectView.as_view(url=settings.STATIC_URL + 'images/logo-mark.svg')),
    path('health', views.health, name='health'),
    path('health/', views.health),
    # Use the site login page for both customers and admins.
    path('admin/login/', RedirectView.as_view(url='/account/login/?next=/admin/', permanent=False)),
    path('admin/sales-overview/', dashboard_views.sales_overview, name='admin-sales-overview'),
    path('admin/inventory/', dashboard_views.inventory, name='admin-inventory'),
    path('admin/customers/', dashboard_views.customers, name='admin-customers'),
    path('admin/reports/', dashboard_views.reports, name='admin-reports'),
    path('admin/settings/', dashboard_views.settings, name='admin-settings'),
    path('admin/search/', dashboard_views.search, name='admin-search'),
    path('admin/export/orders/', dashboard_views.export_orders, name='admin-export-orders'),
    path('admin/export/products/', dashboard_views.export_products, name='admin-export-products'),
    path('admin/learning/', learning_dashboard_views.learning_overview, name='admin-learning-overview'),
    path('admin/learning/bookings/', learning_dashboard_views.booking_management, name='admin-learning-bookings'),
    path('admin/learning/bookings/export/', learning_dashboard_views.export_bookings, name='admin-learning-bookings-export'),
    path('admin/learning/notifications/', learning_dashboard_views.notification_center, name='admin-learning-notifications'),
    path('admin/learning/reports/', learning_dashboard_views.learning_reports, name='admin-learning-reports'),
    path('admin/', admin.site.urls),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('robots.txt', views.robots, name='robots'),
    path('manifest.webmanifest', views.pwa_manifest, name='pwa-manifest'),
    path('sw.js', views.service_worker, name='pwa-service-worker'),
    path('offline/', views.offline, name='offline'),
    path('gallery/', include('gallery.urls')),
    path('learning/', include('learning.urls')),
    path('videos/', include('videos.urls')),
    path('', include('store.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    # Render's filesystem is ephemeral, but serving uploaded media from the
    # process keeps product/gallery photos visible until a deploy or restart.
    # For permanent media storage, move uploads to object storage (S3/R2/etc.).
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
