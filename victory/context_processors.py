from django.templatetags.static import static


SITE_NAME = 'Malandula Enterprise and General Supplies'


def _safe_static(path, fallback='/static/' + 'images/hero.jpg'):
    """Resolve a static URL without turning a missing manifest into a 500.

    In production we use a hashed manifest (collectstatic). If the manifest
    is missing or stale, fall back to the unhashed static path so pages still
    render; collectstatic during the build remains the real fix.
    """
    try:
        return static(path)
    except Exception:
        # Fall back to a plain static URL path (no manifest lookup).
        clean = str(path).lstrip('/')
        return f'/static/{clean}'


def seo(request):
    """Shared metadata used by the base template on every public page."""
    return {
        'site_name': SITE_NAME,
        'canonical_url': request.build_absolute_uri(request.path),
        'og_image_url': request.build_absolute_uri(_safe_static('images/hero.jpg')),
    }
