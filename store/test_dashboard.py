from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, ContactMessage, Order, OrderItem, Product


class DashboardPagesTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            username='dashboard-admin',
            password='test-pass-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.staff)

        self.category = Category.objects.create(name='Natural Honey')
        self.product = Product.objects.create(
            category=self.category,
            name='Test Honey Jar',
            slug='test-honey-jar',
            short_description='Honey jar',
            description='Honey for tests',
            price=Decimal('12000.00'),
            stock=2,
        )
        self.order = Order.objects.create(
            full_name='Test Customer',
            phone='0999000000',
            location='Dwangwa',
            total=Decimal('24000.00'),
            status='pending',
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name=self.product.name,
            unit_price=Decimal('12000.00'),
            quantity=2,
        )
        completed = Order.objects.create(
            full_name='Second Customer',
            phone='0999000001',
            location='Lilongwe',
            total=Decimal('36000.00'),
            status='delivered',
        )
        OrderItem.objects.create(
            order=completed,
            product=self.product,
            product_name=self.product.name,
            unit_price=Decimal('12000.00'),
            quantity=3,
        )
        Order.objects.create(
            full_name='Cancelled Customer',
            phone='0999000002',
            location='Salima',
            total=Decimal('5000.00'),
            status='cancelled',
        )
        ContactMessage.objects.create(
            name='Test Enquirer',
            subject='Bulk order question',
            message='Do you supply in bulk?',
        )

    def test_dashboard_pages_are_available_to_staff(self):
        pages = {
            'admin:index': None,
            'admin-sales-overview': None,
            'admin-inventory': None,
            'admin-customers': None,
            'admin-reports': None,
            'admin-settings': None,
        }
        for name, args in pages.items():
            response = self.client.get(reverse(name, args=args))
            self.assertEqual(response.status_code, 200, name)

        response = self.client.get(reverse('admin-search'), {'q': 'Test Honey'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Honey Jar')

    def test_dashboard_uses_live_order_data(self):
        response = self.client.get(reverse('admin:index'))
        html = response.content.decode()

        self.assertContains(response, 'MK 60,000')
        self.assertContains(response, 'Test Honey Jar')
        self.assertContains(response, '2 left')
        self.assertContains(response, 'Bulk order question')
        self.assertContains(response, self.order.reference)
        self.assertIn('malandula-dashboard-data', html)
        self.assertIn('"pending": 1', html)
        self.assertIn('"completed": 1', html)
        self.assertIn('"cancelled": 1', html)

    def test_best_seller_and_honey_units_come_from_order_items(self):
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'Test Honey Jar')
        self.assertContains(response, '5 units')

    def test_custom_pages_require_staff(self):
        User = get_user_model()
        customer = User.objects.create_user(username='customer', password='test-pass-123')
        self.client.force_login(customer)

        for name in (
            'admin-sales-overview', 'admin-inventory', 'admin-customers',
            'admin-reports', 'admin-settings', 'admin-search',
            'admin-export-orders', 'admin-export-products',
        ):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn('/admin/login/', response['Location'])

    def test_csv_exports_contain_live_records(self):
        response = self.client.get(reverse('admin-export-orders'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        self.assertIn(self.order.reference, response.content.decode())

        response = self.client.get(reverse('admin-export-products'))
        self.assertIn('Test Honey Jar', response.content.decode())
