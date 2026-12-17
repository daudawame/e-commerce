import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from victory.db_diagnostics import collect_database_diagnostics
from victory.settings import _dns_resolves
from victory.diagnostics import diagnostics
from victory.error_handlers import handler404, handler500
from victory.middleware import ExceptionLoggingMiddleware, get_last_error

from gallery.models import GalleryCategory
from learning.models import FAQ
from store.models import Category, Product
from videos.models import Video, VideoCategory


TEMP_MEDIA_ROOT = tempfile.mkdtemp(prefix='malandula-seo-tests-')


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class SeoAndPerformanceTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def create_product(self, with_image=False):
        category = Category.objects.create(name='Natural Honey')
        image = None
        if with_image:
            buffer = BytesIO()
            Image.new('RGB', (900, 600), '#f5a900').save(buffer, format='PNG')
            image = SimpleUploadedFile(
                'responsive-honey.png',
                buffer.getvalue(),
                content_type='image/png',
            )
        return Product.objects.create(
            category=category,
            name='Responsive Test Honey',
            short_description='A small jar of test honey.',
            description='A full description for the test product.',
            price='4500.00',
            stock=5,
            image=image,
        )

    def test_sitemap_and_robots(self):
        product = self.create_product()
        Video.objects.create(
            title='Sitemap Video',
            description='A published video for the sitemap.',
            category=VideoCategory.objects.create(name='Sitemap Category'),
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            is_published=True,
        )

        response = self.client.get(reverse('sitemap'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<urlset')
        self.assertContains(response, product.get_absolute_url())
        self.assertContains(response, '/learning/faq/')
        self.assertContains(response, '/gallery/')

        response = self.client.get(reverse('robots'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain')
        self.assertContains(response, 'Disallow: /admin/')
        self.assertContains(response, f'Sitemap: http://testserver{reverse("sitemap")}')

    def test_home_has_seo_metadata_and_deferred_assets(self):
        response = self.client.get(reverse('store:home'))
        html = response.content.decode()

        self.assertContains(response, '<link rel="canonical" href="http://testserver/">')
        self.assertContains(response, '<meta property="og:type" content="website">')
        self.assertContains(response, '"@type": "WebSite"')
        self.assertIn('rel="preload" as="image"', html)
        self.assertIn('defer src="/static/js/gallery.js"', html)
        self.assertNotIn('css/shop.css', html)

    def test_shop_filter_has_unique_title_and_canonical(self):
        category = Category.objects.create(name='Beeswax By-Products')
        response = self.client.get(reverse('store:shop'), {'category': category.slug})
        html = response.content.decode()

        self.assertIn(f'{category.name} | Shop | Malandula Enterprise', html)
        self.assertIn(
            f'<link rel="canonical" href="http://testserver/shop/?category={category.slug}">',
            html,
        )

    def test_product_metadata_and_responsive_image(self):
        product = self.create_product(with_image=True)
        response = self.client.get(product.get_absolute_url())
        html = response.content.decode()

        self.assertContains(response, '"@type": "Product"')
        self.assertContains(response, '"priceCurrency": "MWK"')
        self.assertContains(response, '<meta property="og:type" content="product">')
        self.assertContains(response, f'aria-current="page">{product.name}')
        self.assertIn('srcset=', html)
        self.assertIn('width="900"', html)
        self.assertIn('height="600"', html)
        self.assertIn('fetchpriority="high"', html)

    def test_video_detail_avoids_automatic_video_load(self):
        category = VideoCategory.objects.create(name='Responsive Category')
        video = Video.objects.create(
            title='A Direct Video',
            description='A video served from a direct link.',
            category=category,
            video_url='https://example.com/sample.mp4',
            duration='8:24',
            is_published=True,
        )

        response = self.client.get(video.get_absolute_url())
        html = response.content.decode()

        self.assertContains(response, '"@type": "VideoObject"')
        self.assertContains(response, '"duration": "PT8M24S"')
        self.assertIn('preload="metadata"', html)
        self.assertNotIn(' autoplay', html)
        self.assertIn('defer src="/static/js/video-player.js"', html)

    def test_faq_schema(self):
        FAQ.objects.create(
            question='How do I store honey?',
            answer='Keep it in a cool, dry place.',
            is_published=True,
        )

        response = self.client.get(reverse('learning:faq'))
        self.assertContains(response, '"@type": "FAQPage"')
        self.assertContains(response, 'How do I store honey?')

    def test_contact_form_errors_are_announced_and_linked(self):
        response = self.client.post(reverse('store:contact'), {})
        html = response.content.decode()

        self.assertIn('role="alert" tabindex="-1" id="form-error-summary"', html)
        self.assertIn('id="error-name"', html)
        self.assertIn('aria-invalid="true"', html)
        self.assertIn('aria-describedby="error-name"', html)


class EmptyContentPageTests(TestCase):
    """Public pages must not 500 when optional content has not been created."""

    def test_pages_render_without_business_or_products(self):
        for path in (
            reverse('store:home'),
            reverse('store:shop'),
            reverse('store:about'),
            reverse('store:services'),
            reverse('store:contact'),
            reverse('learning:home'),
            reverse('videos:home'),
            reverse('robots'),
            reverse('offline'),
            reverse('store:login'),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)


class StaticAssetTests(TestCase):
    def test_logo_reference_and_source_file_exist(self):
        from django.conf import settings
        from pathlib import Path

        source = Path(settings.STATICFILES_DIRS[0]) / 'images' / 'logo-mark.svg'
        self.assertTrue(source.is_file(), f'Missing static source: {source}')

        response = self.client.get(reverse('store:home'))
        self.assertContains(response, '/static/images/logo-mark.svg')


@override_settings(
    DEBUG=False,
    DIAGNOSTICS_TOKEN='diagnostic-test-token',
    SECRET_KEY='diagnostic-secret-key-value',
    DATABASE_URL='postgres://user:db-password@localhost:5432/diagnostic_db',
    MAILERS={
        'default': {
            'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
            'OPTIONS': {'password': 'email-password-value'},
        }
    },
)
class DiagnosticsTests(TestCase):
    def test_diagnostics_requires_token(self):
        with override_settings(DIAGNOSTICS_TOKEN=''):
            self.assertEqual(self.client.get('/__diagnostics/').status_code, 404)
        self.assertEqual(self.client.get('/__diagnostics/').status_code, 404)
        self.assertEqual(
            self.client.get('/__diagnostics/', {'token': 'wrong'}).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                '/__diagnostics/', headers={'X-Diagnostics-Token': 'wrong'}
            ).status_code,
            404,
        )

    def test_diagnostics_with_token_is_json_and_redacts_secrets(self):
        response = self.client.get(
            '/__diagnostics/', {'token': 'diagnostic-test-token'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])
        data = response.json()
        self.assertIn('database', data)
        self.assertIn('static', data)
        self.assertIn('last_error', data)
        self.assertIn('database_diagnostics', data)
        self.assertIn('DATABASE_DNS_RESOLVED', data['database_diagnostics'])
        self.assertNotIn('diagnostic-test-token', response.content.decode())
        self.assertNotIn('diagnostic-secret-key-value', response.content.decode())
        self.assertNotIn('db-password', response.content.decode())
        self.assertNotIn('email-password-value', response.content.decode())

    def test_database_diagnostics_are_credential_safe(self):
        data = collect_database_diagnostics(
            database_url=(
                'postgres://diagnostic-user:diagnostic-db-password@'
                'nonexistent.invalid:5432/diagnostic_db'
            ),
            check_connection=False,
        )
        self.assertTrue(data['DATABASE_URL_PRESENT'])
        self.assertEqual(data['DATABASE_HOST'], 'nonexistent.invalid')
        self.assertEqual(data['DATABASE_PORT'], '5432')
        self.assertFalse(data['DATABASE_DNS_RESOLVED'])
        self.assertFalse(data['DATABASE_PORT_REACHABLE'])
        self.assertFalse(data['DATABASE_CONNECTION_SUCCESSFUL'])
        rendered = str(data)
        self.assertNotIn('diagnostic-user', rendered)
        self.assertNotIn('diagnostic-db-password', rendered)
        self.assertNotIn('diagnostic_db', rendered)

    def test_last_error_is_logged_with_path_and_redacted(self):
        request = RequestFactory().get('/boom')
        middleware = ExceptionLoggingMiddleware(lambda req: None)
        error = ValueError(
            'failed with diagnostic-secret-key-value '
            'postgres://user:db-password@localhost:5432/diagnostic_db '
            'diagnostic-test-token email-password-value'
        )
        self.assertIsNone(middleware.process_exception(request, error))

        last_error = get_last_error()
        self.assertEqual(last_error['path'], '/boom')
        self.assertEqual(last_error['type'], 'ValueError')
        safe = last_error['traceback'] + last_error['message']
        for secret in (
            'diagnostic-secret-key-value',
            'db-password',
            'diagnostic-test-token',
            'email-password-value',
        ):
            self.assertNotIn(secret, safe)
        self.assertIn('***', safe)


class SqliteFallbackTests(TestCase):
    def test_dns_resolution_check_uses_real_results(self):
        self.assertFalse(
            _dns_resolves('postgres://u:p@nonexistent.invalid:5432/db')
        )
        self.assertTrue(_dns_resolves('postgres://u:p@localhost:5432/db'))


class DatabaseDiagnosticsCommandTests(TestCase):
    def test_command_reports_safe_keys(self):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command('db_diagnostics', stdout=out)
        text = out.getvalue()
        for key in (
            'DATABASE_URL_PRESENT',
            'DATABASE_HOST_PRESENT',
            'DATABASE_DNS_RESOLVED',
            'DATABASE_PORT_REACHABLE',
            'DATABASE_CONNECTION_SUCCESSFUL',
        ):
            self.assertIn(f'{key}:', text)


class ErrorHandlerTests(TestCase):
    def test_handlers_render_generic_pages_without_context_processors(self):
        request = RequestFactory().get('/missing')
        cases = (
            (handler404, 404, 'Page not found', (request, None)),
            (handler500, 500, 'Something went wrong', (request,)),
        )
        for handler, status, text, args in cases:
            with self.subTest(handler=handler.__name__):
                response = handler(*args)
                self.assertEqual(response.status_code, status)
                self.assertIn(text, response.content.decode())
