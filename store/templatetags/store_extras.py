import json
from decimal import Decimal, InvalidOperation

from django import template
from django.utils.safestring import mark_safe

from store.dashboard_data import build_dashboard_data

register = template.Library()


@register.filter
def mwk(value):
    """Format a number as Malawi Kwacha without the currency prefix."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    if amount == amount.to_integral_value():
        return f'{amount:,.0f}'
    return f'{amount:,.2f}'


@register.filter
def a11y(bound_field, described_by=''):
    """Render a field with error/hint ARIA links without changing its widget."""
    attrs = bound_field.field.widget.attrs.copy()
    ids = [described_by] if described_by else []
    if bound_field.errors:
        attrs['aria-invalid'] = 'true'
        ids.append(f'error-{bound_field.name}')
    if ids:
        attrs['aria-describedby'] = ' '.join(ids)
    return bound_field.as_widget(attrs=attrs)


@register.filter
def jsonld(value):
    """Safely embed a Python dictionary as an inline JSON-LD script body."""
    text = json.dumps(value, ensure_ascii=False)
    for character, replacement in (
        ('<', '\\u003c'),
        ('>', '\\u003e'),
        ('&', '\\u0026'),
    ):
        text = text.replace(character, replacement)
    return mark_safe(text)


@register.inclusion_tag('admin/dashboard.html', takes_context=True)
def admin_dashboard(context):
    """Build the data shown on the custom admin dashboard."""
    data = build_dashboard_data()
    request = context.get('request')
    data['user'] = getattr(request, 'user', None)
    return data
