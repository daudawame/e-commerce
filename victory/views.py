from pathlib import Path

from django.conf import settings
from django.http import FileResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache


def robots(request):
    """Serve a small, dynamic robots file with an absolute sitemap URL."""
    return render(
        request,
        'robots.txt',
        {'sitemap_url': request.build_absolute_uri(reverse('sitemap'))},
        content_type='text/plain',
    )


def pwa_manifest(request):
    """Installable web app metadata generated from named routes."""
    manifest = {
        'name': 'Malandula Enterprise and General Supplies',
        'short_name': 'Malandula',
        'description': 'Natural honey and beekeeping supplies from Dwangwa, Malawi.',
        'start_url': reverse('store:home'),
        'scope': '/',
        'display': 'standalone',
        'orientation': 'portrait-primary',
        'background_color': '#FBF6EC',
        'theme_color': '#164B28',
        'lang': 'en',
        'icons': [
            {
                'src': '/static/icons/icon-192.png',
                'sizes': '192x192',
                'type': 'image/png',
                'purpose': 'any maskable',
            },
            {
                'src': '/static/icons/icon-512.png',
                'sizes': '512x512',
                'type': 'image/png',
                'purpose': 'any maskable',
            },
        ],
        'shortcuts': [
            {
                'name': 'Shop honey',
                'short_name': 'Shop',
                'url': reverse('store:shop'),
            },
            {
                'name': 'Track an order',
                'short_name': 'Track',
                'url': reverse('store:track_order'),
            },
        ],
    }
    response = JsonResponse(manifest, json_dumps_params={'indent': 2})
    response['Content-Type'] = 'application/manifest+json'
    return response


@never_cache
def service_worker(request):
    """Serve the service worker from the project root so its scope is '/'."""
    static_root = Path(settings.STATICFILES_DIRS[0])
    worker_path = static_root / 'sw.js'
    response = FileResponse(
        worker_path.open('rb'),
        content_type='application/javascript',
    )
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Service-Worker-Allowed'] = '/'
    return response


@never_cache
def offline(request):
    """A normal-browser fallback page; never cached by the service worker."""
    response = render(request, 'offline.html')
    response['Cache-Control'] = 'no-store'
    return response


def health(request):
    """Lightweight health check endpoint for uptime probes."""
    return JsonResponse({'status': 'ok'})
