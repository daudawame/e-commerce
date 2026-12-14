from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, ContactMessage, Order, Product


class AdminDashboardTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            username='dashboard-admin',
            password='test-pass-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.staff)

    def test_dashboard_renders_for_staff(self):
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome back, dashboard-admin.')
        self.assertContains(response, 'Sales this week')
        self.assertContains(response, 'Needs attention')
        self.assertContains(response, 'Recent orders')
        self.assertContains(response, 'Manage everything')

    def test_dashboard_shows_live_store_data(self):
        category = Category.objects.create(name='Natural Honey')
        product = Product.objects.create(
            category=category,
            name='Test Honey',
            slug='test-honey',
            short_description='Test jar',
            description='Test description',
            price=Decimal('12000.00'),
            stock=2,
        )
        order = Order.objects.create(
            full_name='Test Customer',
            phone='0999000000',
            location='Dwangwa',
            total=Decimal('24000.00'),
        )
        ContactMessage.objects.create(
            name='Test Enquirer',
            subject='Bulk order question',
            message='Do you supply in bulk?',
        )

        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, '24,000')
        self.assertContains(response, order.reference)
        self.assertContains(response, 'Test Customer')
        self.assertContains(response, 'Bulk order question')
        self.assertContains(response, 'Test Honey')
        self.assertContains(response, '2 left')

    def test_dashboard_requires_staff_access(self):
        User = get_user_model()
        customer = User.objects.create_user(username='customer', password='test-pass-123')
        self.client.force_login(customer)
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response['Location'])
