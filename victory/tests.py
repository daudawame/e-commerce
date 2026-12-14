import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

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
