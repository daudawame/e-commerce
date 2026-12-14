import json
import re
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .cart import Cart
from .models import (
    BulkEnquiry,
    Category,
    DeliveryArea,
    NewsletterMessage,
    NewsletterSubscriber,
    Order,
    Product,
    Promotion,
    PromotionProduct,
    WishlistItem,
)


class CustomerFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name='Natural Honey')
        cls.product = Product.objects.create(
            category=cls.category,
            name='Test Honey',
            slug='test-honey',
            short_description='A test jar of honey.',
            description='Full test description.',
            price=Decimal('12000.00'),
            stock=10,
        )
        cls.area, _ = DeliveryArea.objects.get_or_create(
            name='Dwangwa Trading Centre',
            defaults={'fee': Decimal('0.00')},
        )

    def _customer(self, username='customer'):
        return get_user_model().objects.create_user(
            username=username,
            email=f'{username}@example.com',
            password='StrongPass123!',
        )

    def _set_cart(self, quantity=1, tampered_price='1.00'):
        session = self.client.session
        session['cart'] = {
            str(self.product.pk): {
                'quantity': quantity,
                'price': tampered_price,
            }
        }
        session.save()

    def _checkout_data(self):
        return {
            'full_name': 'Test Customer',
            'phone': '0999000000',
            'email': 'customer@example.com',
            'delivery_area': self.area.pk,
            'delivery_address': 'Dwangwa Trading Centre',
            'delivery_instructions': 'Call on arrival',
            'payment_method': 'cod',
            'notes': '',
        }

    def test_registration_creates_customer_profile(self):
        response = self.client.post(reverse('store:register'), {
            'username': 'newcustomer',
            'email': 'newcustomer@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
            'phone': '0999111222',
        })

        self.assertRedirects(response, reverse('store:profile'))
        user = get_user_model().objects.get(username='newcustomer')
        self.assertEqual(user.email, 'newcustomer@example.com')
        self.assertEqual(user.profile.phone, '0999111222')

    def test_signed_in_customer_can_switch_to_staff_account_for_admin(self):
        customer = self._customer(username='signed-in-customer')
        staff = get_user_model().objects.create_user(
            username='switch-to-staff',
            password='StrongPass123!',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(customer)

        login_page = self.client.get(
            reverse('store:login') + '?next=/admin/',
        )
        self.assertEqual(login_page.status_code, 200)
        self.assertContains(login_page, 'signed in as a customer account')

        response = self.client.post(reverse('store:login'), {
            'username': staff.get_username(),
            'password': 'StrongPass123!',
            'next': '/admin/',
        })
        self.assertRedirects(response, reverse('admin:index'))
        self.assertEqual(
            self.client.get(reverse('admin:index')).status_code,
            200,
        )

    def test_guest_checkout_uses_server_prices_and_ignores_session_price(self):
        self._set_cart(quantity=2)

        response = self.client.post(reverse('store:checkout'), self._checkout_data())

        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertIsNone(order.user)
        self.assertEqual(order.subtotal, Decimal('24000.00'))
        self.assertEqual(order.delivery_fee, Decimal('0.00'))
        self.assertEqual(order.total, Decimal('24000.00'))
        item = order.items.get()
        self.assertEqual(item.unit_price, Decimal('12000.00'))
        self.assertEqual(item.quantity, 2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_tracking_matches_reference_and_phone(self):
        order = Order.objects.create(
            full_name='Track Customer',
            phone='0999 000 000',
            location='Dwangwa',
            total=Decimal('12000.00'),
        )

        response = self.client.post(reverse('store:track_order'), {
            'reference': order.reference.lower(),
            'phone': '0999000000',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, order.reference)
        self.assertContains(response, 'Order Received')

        wrong = self.client.post(reverse('store:track_order'), {
            'reference': order.reference,
            'phone': '0888111222',
        })
        self.assertContains(wrong, 'No order matched those details.')

    def test_wishlist_requires_login_and_moves_items_to_cart(self):
        add_url = reverse('store:wishlist_add', args=[self.product.pk])
        response = self.client.post(add_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/account/login/', response['Location'])

        user = self._customer()
        self.client.force_login(user)
        self.client.post(add_url)
        self.assertTrue(WishlistItem.objects.filter(user=user, product=self.product).exists())

        wishlist_page = self.client.get(reverse('store:wishlist'))
        self.assertContains(wishlist_page, self.product.name)

        self.client.post(reverse('store:wishlist_to_cart', args=[self.product.pk]))
        self.assertFalse(WishlistItem.objects.filter(user=user, product=self.product).exists())
        self.assertEqual(Cart(self.client).cart[str(self.product.pk)]['quantity'], 1)

    def test_comparison_is_available_to_guests(self):
        self.client.post(reverse('store:compare_add', args=[self.product.pk]))

        response = self.client.get(reverse('store:compare'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertContains(response, self.category.name)

        self.client.post(reverse('store:compare_remove', args=[self.product.pk]))
        cleared = self.client.get(reverse('store:compare'))
        self.assertContains(cleared, 'Nothing to compare yet')

    def test_promotion_price_is_used_on_pages_and_at_checkout(self):
        now = timezone.now()
        promotion = Promotion.objects.create(
            name='Harvest Special',
            slug='harvest-special',
            description='A short-lived offer.',
            discount_type='fixed',
            discount_value=Decimal('3000.00'),
            starts_at=now - timedelta(days=1),
            ends_at=now + timedelta(days=1),
            is_active=True,
        )
        PromotionProduct.objects.create(
            promotion=promotion,
            product=self.product,
            promotion_price=Decimal('9000.00'),
        )

        detail = self.client.get(self.product.get_absolute_url())
        self.assertContains(detail, 'Harvest Special')
        self.assertContains(detail, '9,000')

        offers = self.client.get(reverse('store:offers'))
        self.assertContains(offers, self.product.name)
        self.assertContains(offers, '9,000')

        self._set_cart(quantity=2)
        self.client.post(reverse('store:checkout'), self._checkout_data())
        order = Order.objects.get()
        self.assertEqual(order.subtotal, Decimal('18000.00'))
        self.assertEqual(order.items.get().unit_price, Decimal('9000.00'))

    def test_bulk_enquiry_is_saved_with_new_status(self):
        response = self.client.post(reverse('store:bulk_enquiry'), {
            'business_name': 'Nkhotakota Shop',
            'contact_person': 'Amina Banda',
            'phone': '0999888777',
            'email': 'amina@example.com',
            'product': self.product.pk,
            'product_requested': '',
            'quantity': 24,
            'delivery_location': 'Dwangwa',
            'additional_information': 'Please send a quote.',
        })

        self.assertRedirects(response, reverse('store:bulk_enquiry'))
        enquiry = BulkEnquiry.objects.get()
        self.assertEqual(enquiry.status, 'new')
        self.assertEqual(enquiry.product, self.product)
        self.assertEqual(enquiry.quantity, 24)

    def test_newsletter_opt_in_and_published_updates(self):
        response = self.client.post(reverse('store:newsletter_subscribe'), {
            'email': 'Subscriber@Example.com',
        })
        self.assertEqual(response.status_code, 302)
        subscriber = NewsletterSubscriber.objects.get()
        self.assertEqual(subscriber.email, 'subscriber@example.com')
        self.assertTrue(subscriber.is_active)
        self.assertEqual(subscriber.source, 'website')

        published = NewsletterMessage.objects.create(
            title='New honey delivery',
            body='Details of the latest delivery.',
            status='published',
        )
        NewsletterMessage.objects.create(
            title='Internal draft',
            body='Not for customers.',
            status='draft',
        )

        listing = self.client.get(reverse('store:newsletter_list'))
        self.assertContains(listing, published.title)
        self.assertNotContains(listing, 'Internal draft')
        self.assertEqual(
            self.client.get(reverse('store:newsletter_detail', args=[published.slug])).status_code,
            200,
        )

    def test_pwa_sitemap_and_robots_routes(self):
        manifest_response = self.client.get(reverse('pwa-manifest'))
        self.assertEqual(manifest_response['Content-Type'], 'application/manifest+json')
        manifest = json.loads(manifest_response.content)
        self.assertEqual(manifest['display'], 'standalone')
        self.assertTrue(any(shortcut['url'] == reverse('store:track_order') for shortcut in manifest['shortcuts']))

        worker = self.client.get(reverse('pwa-service-worker'))
        self.assertEqual(worker.status_code, 200)
        self.assertEqual(worker['Service-Worker-Allowed'], '/')
        self.assertIn('no-store', worker['Cache-Control'])
        self.assertContains(worker, "request.mode === 'navigate'")

        offline = self.client.get(reverse('offline'))
        self.assertIn('no-store', offline['Cache-Control'])
        self.assertContains(offline, 'You are offline')

        sitemap = self.client.get(reverse('sitemap'))
        self.assertContains(sitemap, reverse('store:offers'))
        self.assertContains(sitemap, reverse('store:delivery_info'))
        self.assertContains(sitemap, self.product.get_absolute_url())

        robots = self.client.get(reverse('robots'))
        self.assertContains(robots, 'Disallow: /checkout/')
        self.assertContains(robots, 'Sitemap:')

    def test_public_and_private_pages_render(self):
        public_routes = [
            'store:home',
            'store:shop',
            'store:offers',
            'store:product_detail',
            'store:bulk_enquiry',
            'store:delivery_info',
            'store:newsletter_list',
            'store:about',
            'store:services',
            'store:contact',
            'store:track_order',
        ]
        for route in public_routes:
            url = reverse(route, args=[self.product.slug]) if route == 'store:product_detail' else reverse(route)
            self.assertEqual(self.client.get(url).status_code, 200, route)

        user = self._customer()
        self.client.force_login(user)
        for route in [
            'store:profile',
            'store:order_history',
            'store:wishlist',
            'store:compare',
            'store:notifications',
        ]:
            self.assertEqual(self.client.get(reverse(route)).status_code, 200, route)

    def test_admin_sidebar_exposes_all_management_links(self):
        staff = get_user_model().objects.create_user(
            username='staff-user',
            password='StrongPass123!',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(staff)

        response = self.client.get(reverse('admin:index'))
        html = response.content.decode()
        self.assertEqual(html.count('class="admin-nav-link'), 30)
        for label in [
            'Promotions',
            'Delivery areas',
            'Bulk enquiries',
            'Product reviews',
            'Testimonials',
            'Subscribers',
            'Business updates',
            'Business information',
            'Learning overview',
            'Learning materials',
            'Tutorials',
            'Video tutorials',
            'Training programmes',
            'Training sessions',
            'Booking management',
            'Learning reports',
        ]:
            self.assertIn(label, html)


class ServicePresentationTests(TestCase):
    SERVICE_IMAGES = [
        'service-beekeeping.jpg',
        'service_fish_farming.jpg',
        'service_borehole.jpg',
        'service-wildlife.jpg',
        'service_afforestation.jpg',
        'service-equipment.jpg',
    ]

    def test_every_service_image_reference_resolves_to_a_static_file(self):
        for route in ('store:home', 'store:services'):
            response = self.client.get(reverse(route))
            self.assertEqual(response.status_code, 200)
            for filename in re.findall(
                r'images/services/([^"\'\s]+)',
                response.content.decode(),
            ):
                with self.subTest(route=route, image=filename):
                    self.assertIsNotNone(
                        finders.find(f'images/services/{filename}'),
                        f'{filename} is referenced on {route} but is missing',
                    )

    def test_home_service_cards_share_one_image_size(self):
        response = self.client.get(reverse('store:home'))
        html = response.content.decode()

        self.assertEqual(html.count('class="service-card"'), 6)
        self.assertEqual(html.count('class="service-card-image"'), 6)
        card_images = re.findall(
            r'class="service-card-image"[^>]*width="800" height="600"',
            html,
        )
        self.assertEqual(len(card_images), 6)

    def test_service_detail_images_share_one_image_size(self):
        response = self.client.get(reverse('store:services'))
        html = response.content.decode()

        self.assertEqual(html.count('class="service-detail-media"'), 6)
        self.assertEqual(html.count('width="800" height="600"'), 6)

    def test_home_and_gallery_pages_load_their_component_styles(self):
        home = self.client.get(reverse('store:home'))
        self.assertContains(home, 'css/gallery.css')
        self.assertContains(home, 'css/videos.css')
        self.assertContains(home, 'css/advanced.css')

        gallery = self.client.get(reverse('gallery:home'))
        self.assertContains(gallery, 'css/gallery.css')
        self.assertContains(gallery, 'css/learning.css')
