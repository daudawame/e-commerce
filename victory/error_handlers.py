"""Friendly error pages that never run context processors.

Django's default 404/500 views render templates with a RequestContext, which
runs every context processor. If a context processor itself fails (for example
because the database is unavailable), the error page can fail too. Rendering
with a plain context keeps the friendly page reliable.
"""

from django.http import HttpResponse
from django.template.loader import get_template


def _render(template_name, status):
    template = get_template(template_name)
    return HttpResponse(template.render({}), status=status)


def handler404(request, exception):
    return _render('404.html', 404)


def handler500(request):
    return _render('500.html', 500)
