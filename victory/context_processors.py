from django.templatetags.static import static


SITE_NAME = 'Malandula Enterprise and General Supplies'


def seo(request):
    """Shared metadata used by the base template on every public page."""
    return {
        'site_name': SITE_NAME,
        'canonical_url': request.build_absolute_uri(request.path),
        'og_image_url': request.build_absolute_uri(static('images/hero.jpg')),
    }
