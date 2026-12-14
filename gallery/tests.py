import shutil
import tempfile
from io import BytesIO
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import GalleryCategory, GalleryImage
from .validators import validate_gallery_image

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='malandula-gallery-tests-')


def make_image(name='photo.png'):
    buffer = BytesIO()
    Image.new('RGB', (6, 4), '#164B28').save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


def make_photo(title, category, **kwargs):
    defaults = {
        'title': title,
        'category': category,
        'image': make_image(),
    }
    defaults.update(kwargs)
    return GalleryImage.objects.create(**defaults)


class GallerySeedTests(TestCase):
    def test_seed_creates_all_seven_categories_once(self):
        call_command('seed_gallery', verbosity=0)
        call_command('seed_gallery', verbosity=0)

        self.assertEqual(GalleryCategory.objects.count(), 7)
        self.assertEqual(
            list(GalleryCategory.objects.values_list('name', flat=True)),
            [
                'Beekeeping activities',
                'Honey harvesting',
                'Honey processing',
                'Beekeeping training',
                'Beehive installation',
                'Community activities',
                'Business events',
            ],
        )
        self.assertTrue(
            GalleryCategory.objects.filter(slug='beekeeping-activities').exists()
        )
        self.assertEqual(GalleryImage.objects.count(), 0)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class GalleryModelTests(TestCase):
    def setUp(self):
        self.category = GalleryCategory.objects.create(name='Honey harvesting')

    def test_category_slug_and_published_count(self):
        self.assertEqual(self.category.slug, 'honey-harvesting')
        self.assertEqual(self.category.get_absolute_url(), '/gallery/category/honey-harvesting/')
        self.assertEqual(self.category.published_count, 0)

        make_photo('Public jar', self.category, is_published=True)
        make_photo('Hidden jar', self.category)
        self.category.refresh_from_db()
        self.assertEqual(self.category.published_count, 1)

    def test_photo_slugs_are_generated_and_unique(self):
        first = make_photo('Harvest day', self.category)
        second = make_photo('Harvest day', self.category)

        self.assertEqual(first.slug, 'harvest-day')
        self.assertEqual(second.slug, 'harvest-day-2')
        self.assertTrue(first.image.name.startswith('gallery/photos/'))

    def test_published_manager_hides_drafts(self):
        public = make_photo('Public photo', self.category, is_published=True)
        draft = make_photo('Internal draft photo', self.category)
        home_public = make_photo(
            'Homepage photo',
            self.category,
            is_published=True,
            show_on_home=True,
        )
        home_draft = make_photo(
            'Hidden homepage draft',
            self.category,
            show_on_home=True,
        )

        self.assertEqual(set(GalleryImage.published.all()), {public, home_public})
        self.assertNotIn(draft, GalleryImage.published.all())
        self.assertNotIn(home_draft, GalleryImage.published.all())
        self.assertEqual(
            set(GalleryImage.published.filter(show_on_home=True)), {home_public}
        )

    def test_photo_helpers(self):
        photo = make_photo(
            'Processing honey',
            self.category,
            description=('Detailed notes about the photo. ' * 10).strip(),
            is_published=True,
        )
        self.assertIn('...', photo.short_description)
        self.assertLessEqual(len(photo.short_description), 140)
        self.assertEqual(photo.image_url, photo.image.url)
        self.assertEqual(photo.get_absolute_url(), f'/gallery/#photo-{photo.pk}')


class GalleryValidatorTests(TestCase):
    def test_accepts_web_image_formats(self):
        for name in ('photo.jpg', 'photo.JPEG', 'photo.png', 'photo.webp', 'photo.gif'):
            validate_gallery_image(SimpleNamespace(name=name, size=1024))

    def test_rejects_unsupported_format(self):
        with self.assertRaises(ValidationError):
            validate_gallery_image(SimpleNamespace(name='photo.pdf', size=1024))

    def test_rejects_files_larger_than_ten_megabytes(self):
        with self.assertRaises(ValidationError):
            validate_gallery_image(
                SimpleNamespace(name='photo.jpg', size=10 * 1024 * 1024 + 1)
            )


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class GalleryAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='gallery-admin', email='', password='test-pass-123',
        )
        self.client.force_login(self.user)
        self.category = GalleryCategory.objects.create(name='Beekeeping activities')

    def test_category_admin_create_edit_and_delete(self):
        response = self.client.post(reverse('admin:gallery_gallerycategory_add'), {
            'name': 'Business events',
            'slug': 'business-events',
            'description': 'Photos from business events.',
            'icon': 'fa-solid fa-calendar-days',
            'order': 1,
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        category = GalleryCategory.objects.get(slug='business-events')
        self.assertEqual(category.description, 'Photos from business events.')

        response = self.client.post(
            reverse('admin:gallery_gallerycategory_change', args=[category.pk]),
            {
                'name': 'Community activities',
                'slug': category.slug,
                'description': 'Photos from community activities.',
                'icon': 'fa-solid fa-users',
                'order': 2,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        category.refresh_from_db()
        self.assertEqual(category.name, 'Community activities')

        self.assertEqual(
            self.client.get(
                reverse('admin:gallery_gallerycategory_changelist')
            ).status_code,
            200,
        )

        response = self.client.post(
            reverse('admin:gallery_gallerycategory_delete', args=[category.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(GalleryCategory.objects.filter(pk=category.pk).exists())

    def test_photo_admin_upload_edit_actions_and_delete(self):
        response = self.client.post(reverse('admin:gallery_galleryimage_add'), {
            'title': 'Inspecting the hives',
            'slug': 'inspecting-the-hives',
            'category': self.category.pk,
            'description': 'The team checks each hive.',
            'image': make_image('inspection.png'),
            'order': 1,
            'is_published': 'on',
            'show_on_home': 'on',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        photo = GalleryImage.objects.get(slug='inspecting-the-hives')
        self.assertTrue(photo.is_published)
        self.assertTrue(photo.show_on_home)
        self.assertTrue(photo.image.name.startswith('gallery/photos/'))
        self.assertEqual(photo.description, 'The team checks each hive.')

        change_url = reverse('admin:gallery_galleryimage_change', args=[photo.pk])
        response = self.client.get(change_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Current image')

        response = self.client.post(change_url, {
            'title': 'Hive inspection at the apiary',
            'slug': photo.slug,
            'category': self.category.pk,
            'description': 'The team checks each hive before harvest.',
            'image': '',
            'order': 2,
            'is_published': 'on',
            'show_on_home': 'on',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        photo.refresh_from_db()
        self.assertEqual(photo.title, 'Hive inspection at the apiary')
        self.assertTrue(photo.image.name.startswith('gallery/photos/'))

        changelist_url = reverse('admin:gallery_galleryimage_changelist')
        response = self.client.post(changelist_url, {
            'action': 'unpublish_photos',
            '_selected_action': [photo.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        photo.refresh_from_db()
        self.assertFalse(photo.is_published)

        response = self.client.post(changelist_url, {
            'action': 'publish_photos',
            '_selected_action': [photo.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        photo.refresh_from_db()
        self.assertTrue(photo.is_published)

        response = self.client.post(changelist_url, {
            'action': 'remove_from_homepage',
            '_selected_action': [photo.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        photo.refresh_from_db()
        self.assertFalse(photo.show_on_home)

        draft = make_photo('Unfinished photo', self.category)
        response = self.client.post(changelist_url, {
            'action': 'add_to_homepage',
            '_selected_action': [photo.pk, draft.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        photo.refresh_from_db()
        draft.refresh_from_db()
        self.assertTrue(photo.show_on_home)
        self.assertFalse(draft.show_on_home)

        response = self.client.post(
            reverse('admin:gallery_galleryimage_delete', args=[photo.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(GalleryImage.objects.filter(pk=photo.pk).exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class GalleryPublicViewTests(TestCase):
    def setUp(self):
        self.activities = GalleryCategory.objects.create(
            name='Beekeeping activities', slug='beekeeping-activities'
        )
        self.processing = GalleryCategory.objects.create(
            name='Honey processing', slug='honey-processing'
        )
        self.hive_photo = make_photo(
            'Hive inspection',
            self.activities,
            description='Checking the colony.',
            is_published=True,
            order=1,
        )
        self.processing_photo = make_photo(
            'Bottling honey',
            self.processing,
            description='Filling jars after processing.',
            is_published=True,
            order=2,
        )
        self.draft = make_photo(
            'Internal draft photo',
            self.activities,
            is_published=False,
        )

    def test_gallery_home_shows_only_published_photos(self):
        response = self.client.get(reverse('gallery:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Business activities')
        self.assertContains(response, self.hive_photo.title)
        self.assertContains(response, self.processing_photo.title)
        self.assertNotContains(response, self.draft.title)
        self.assertContains(response, 'data-lightbox-trigger')
        self.assertContains(
            response, f'data-src="{self.hive_photo.image.url}"'
        )
        self.assertContains(
            response, f'aria-label="Open {self.hive_photo.title} in the photo viewer"'
        )

    def test_category_pages_and_search(self):
        category_page = self.client.get(self.activities.get_absolute_url())
        self.assertEqual(category_page.status_code, 200)
        self.assertContains(category_page, self.hive_photo.title)
        self.assertNotContains(category_page, self.processing_photo.title)
        self.assertNotContains(category_page, self.draft.title)

        missing = self.client.get(reverse('gallery:category', args=['does-not-exist']))
        self.assertEqual(missing.status_code, 404)

        search = self.client.get(reverse('gallery:home'), {'q': 'bottling'})
        self.assertContains(search, self.processing_photo.title)
        self.assertNotContains(search, self.hive_photo.title)

    def test_gallery_pagination(self):
        for number in range(12):
            make_photo(
                f'Extra Photo {number:02d}',
                self.activities,
                is_published=True,
            )

        first_page = self.client.get(reverse('gallery:home'))
        self.assertContains(first_page, 'Extra Photo 11')
        self.assertContains(first_page, 'Extra Photo 00')
        self.assertNotContains(first_page, self.hive_photo.title)

        second_page = self.client.get(reverse('gallery:home'), {'page': 2})
        self.assertContains(second_page, self.hive_photo.title)
        self.assertContains(second_page, self.processing_photo.title)
        self.assertNotContains(second_page, 'Extra Photo 11')

    def test_empty_state_when_no_photos_are_published(self):
        GalleryImage.objects.all().delete()

        response = self.client.get(reverse('gallery:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No photos found')
        self.assertContains(response, 'Published activity photos will appear here')

    def test_lightbox_markup_and_navigation(self):
        response = self.client.get(reverse('gallery:home'))
        html = response.content.decode()
        self.assertEqual(html.count('id="galleryLightbox"'), 1)
        self.assertIn('role="dialog"', html)
        self.assertIn('data-lightbox-close', html)
        self.assertIn('data-lightbox-prev', html)
        self.assertIn('data-lightbox-next', html)
        self.assertEqual(html.count('/static/js/gallery.js'), 1)
        self.assertIn('href="/gallery/"', html)
        self.assertIn('Photo Gallery', html)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class GalleryHomepageTests(TestCase):
    def setUp(self):
        self.category = GalleryCategory.objects.create(name='Honey harvesting')
        self.featured = make_photo(
            'Featured harvest photo',
            self.category,
            is_published=True,
            show_on_home=True,
        )
        self.ordinary = make_photo(
            'Ordinary harvest photo',
            self.category,
            is_published=True,
        )
        self.hidden = make_photo(
            'Unpublished harvest photo',
            self.category,
            show_on_home=True,
        )

    def test_homepage_shows_selected_published_photos(self):
        response = self.client.get(reverse('store:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.featured.title)
        self.assertContains(response, 'data-lightbox-trigger')
        self.assertContains(response, f'data-src="{self.featured.image.url}"')
        self.assertNotContains(response, self.ordinary.title)
        self.assertNotContains(response, self.hidden.title)
        self.assertContains(response, 'View Full Gallery')

    def test_homepage_empty_state_when_nothing_is_selected(self):
        self.featured.show_on_home = False
        self.featured.save()

        response = self.client.get(reverse('store:home'))
        self.assertContains(response, 'Gallery photos are being added')
        self.assertNotContains(response, self.featured.title)


def tearDownModule():
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
