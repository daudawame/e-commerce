"""Staff-only views for the custom Malandula administrator dashboard."""

import csv

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render

from .dashboard_data import build_dashboard_data, dashboard_links
from .models import ContactMessage, Order, Product


@staff_member_required
def sales_overview(request):
    context = build_dashboard_data()
    context['page_title'] = 'Sales overview'
    return render(request, 'admin/sales_overview.html', context)


@staff_member_required
def inventory(request):
    context = build_dashboard_data()
    context['page_title'] = 'Inventory management'
    products = Product.objects.select_related('category').order_by('stock', 'name')
    context['inventory_products'] = products
    return render(request, 'admin/inventory.html', context)


@staff_member_required
def customers(request):
    context = build_dashboard_data()
    context['page_title'] = 'Customers'
    return render(request, 'admin/customers.html', context)


@staff_member_required
def reports(request):
    context = build_dashboard_data()
    context['page_title'] = 'Reports and analytics'
    return render(request, 'admin/reports.html', context)


@staff_member_required
def settings(request):
    return render(request, 'admin/settings.html', {
        'page_title': 'Settings',
        'links': dashboard_links(),
    })


@staff_member_required
def search(request):
    query = request.GET.get('q', '').strip()[:120]
    results = {'orders': [], 'products': [], 'messages': []}
    if query:
        results['orders'] = Order.objects.filter(
            Q(reference__icontains=query)
            | Q(full_name__icontains=query)
            | Q(phone__icontains=query)
        ).order_by('-created_at')[:20]
        results['products'] = Product.objects.filter(
            Q(name__icontains=query) | Q(short_description__icontains=query)
        ).order_by('name')[:20]
        results['messages'] = ContactMessage.objects.filter(
            Q(subject__icontains=query) | Q(name__icontains=query)
        ).order_by('-created_at')[:20]
    return render(request, 'admin/search_results.html', {
        'page_title': 'Search',
        'query': query,
        'results': results,
        'result_count': sum(len(items) for items in results.values()),
        'links': dashboard_links(),
    })


def _csv_response(filename, header, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response


@staff_member_required
def export_orders(request):
    rows = []
    for order in Order.objects.order_by('-created_at'):
        items = '; '.join(
            f'{item.quantity} x {item.product_name}' for item in order.items.all()
        )
        rows.append([
            order.reference,
            order.created_at.isoformat(),
            order.full_name,
            order.phone,
            order.email,
            order.location,
            order.get_payment_method_display(),
            order.get_status_display(),
            f'{order.total:.2f}',
            items,
        ])
    return _csv_response(
        'malandula-orders.csv',
        ['Reference', 'Date', 'Customer', 'Phone', 'Email', 'Location',
         'Payment', 'Status', 'Total (MK)', 'Items'],
        rows,
    )


@staff_member_required
def export_products(request):
    rows = [
        [
            product.name,
            product.category.name,
            f'{product.price:.2f}',
            product.stock,
            'Active' if product.is_active else 'Hidden',
            product.unit,
        ]
        for product in Product.objects.select_related('category').order_by('category__name', 'name')
    ]
    return _csv_response(
        'malandula-products.csv',
        ['Product', 'Category', 'Price (MK)', 'Stock', 'Visibility', 'Unit'],
        rows,
    )
