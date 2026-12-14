import shutil
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Video, VideoCategory
from .validators import validate_video_file, validate_video_url, youtube_video_id

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='malandula-video-tests-')


def make_uploaded_file(name='lesson.mp4', content=b'video-bytes', content_type='video/mp4'):
    return SimpleUploadedFile(name, content, content_type=content_type)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class VideoValidatorTests(TestCase):
    def test_youtube_id_extraction(self):
        self.assertEqual(
            youtube_video_id('https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
            'dQw4w9WgXcQ',
        )
        self.assertEqual(youtube_video_id('https://youtu.be/dQw4w9WgXcQ'), 'dQw4w9WgXcQ')
        self.assertEqual(youtube_video_id('https://example.com/video.mp4'), '')

    def test_video_url_validation(self):
        validate_video_url('https://www.youtube.com/watch?v=dQw4w9WgXcQ')
        validate_video_url('https://cdn.example.com/lesson.mp4')
        for bad_url in (
            'javascript:alert(1)',
            'https://example.com/not-a-video',
            'http://cdn.example.com/lesson.mp4',
            'https://www.youtube.com/watch?v=short',
        ):
            with self.subTest(bad_url=bad_url), self.assertRaises(ValidationError):
                validate_video_url(bad_url)

    def test_video_file_validation(self):
        validate_video_file(make_uploaded_file())
        with self.assertRaises(ValidationError):
            validate_video_file(make_uploaded_file('malware.exe', content_type='application/octet-stream'))
        with patch('videos.validators.MAX_UPLOAD_SIZE', 5):
            with self.assertRaises(ValidationError):
                validate_video_file(make_uploaded_file(content=b'too-large'))


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class VideoModelTests(TestCase):
    def setUp(self):
        self.category = VideoCategory.objects.create(name='Beekeeping Basics')

    def test_slugs_are_generated_and_unique(self):
        first = Video.objects.create(
            title='Introduction to Beekeeping',
            category=self.category,
            description='Learn the basics.',
            video_url='https://youtu.be/dQw4w9WgXcQ',
        )
        second = Video.objects.create(
            title='Introduction to Beekeeping',
            category=self.category,
            description='Another video.',
            video_url='https://youtu.be/dQw4w9WgXcQ',
        )
        self.assertEqual(first.slug, 'introduction-to-beekeeping')
        self.assertEqual(second.slug, 'introduction-to-beekeeping-2')

    def test_youtube_properties(self):
        video = Video.objects.create(
            title='YouTube lesson',
            category=self.category,
            description='Watch on YouTube.',
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        )
        self.assertTrue(video.is_youtube)
        self.assertEqual(video.youtube_id, 'dQw4w9WgXcQ')
        self.assertIn('youtube-nocookie.com/embed/dQw4w9WgXcQ', video.youtube_embed_url)
        self.assertEqual(video.source_url, '')

    def test_uploaded_file_source(self):
        video = Video.objects.create(
            title='Uploaded lesson',
            category=self.category,
            description='Hosted locally.',
            video_file=make_uploaded_file('my-lesson.mp4'),
        )
        self.assertIn('/videos/my-lesson.mp4', video.source_url)
        self.assertEqual(video.video_mime_type, 'video/mp4')
        self.assertFalse(video.is_youtube)

    def test_webm_source_uses_webm_mime_type(self):
        video = Video.objects.create(
            title='WEBM lesson',
            category=self.category,
            description='Hosted locally.',
            video_file=make_uploaded_file('lesson.webm', content_type='video/webm'),
        )
        self.assertEqual(video.video_mime_type, 'video/webm')

    def test_clean_requires_a_source(self):
        video = Video(
            title='No source',
            category=self.category,
            description='Nothing to play.',
        )
        with self.assertRaises(ValidationError) as context:
            video.full_clean()
        self.assertIn('video_file', context.exception.message_dict)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class VideoAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='video-admin', email='', password='test-pass-123',
        )
        self.client.force_login(self.user)
        self.category = VideoCategory.objects.create(name='Honey Production')

    def test_upload_edit_publish_unpublish_and_delete(self):
        add_url = reverse('admin:videos_video_add')
        response = self.client.post(add_url, {
            'title': 'Harvesting Honey',
            'slug': 'harvesting-honey',
            'category': self.category.pk,
            'description': 'How we harvest honey in Dwangwa.',
            'video_file': make_uploaded_file('harvest.mp4'),
            'duration': '8:24',
            'featured': 'on',
            'is_published': 'on',
            'created_at_0': '2026-01-01',
            'created_at_1': '10:00:00',
            'updated_at_0': '2026-01-01',
            'updated_at_1': '10:00:00',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        video = Video.objects.get(slug='harvesting-honey')
        self.assertTrue(video.featured)
        self.assertTrue(video.is_published)
        self.assertEqual(video.duration, '8:24')
        self.assertTrue(video.video_file.name.startswith('videos/'))

        change_url = reverse('admin:videos_video_change', args=[video.pk])
        self.assertEqual(self.client.get(change_url).status_code, 200)
        response = self.client.post(change_url, {
            'title': 'Harvesting Honey (Updated)',
            'slug': 'harvesting-honey',
            'category': self.category.pk,
            'description': 'Updated description.',
            'video_file': '',
            'video_url': '',
            'thumbnail': '',
            'duration': '9:10',
            'featured': 'on',
            'is_published': 'on',
            'created_at_0': '2026-01-01',
            'created_at_1': '10:00:00',
            'updated_at_0': '2026-01-01',
            'updated_at_1': '10:00:00',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        video.refresh_from_db()
        self.assertEqual(video.title, 'Harvesting Honey (Updated)')
        self.assertEqual(video.duration, '9:10')

        changelist_url = reverse('admin:videos_video_changelist')
        response = self.client.post(changelist_url, {
            'action': 'unpublish_videos',
            '_selected_action': [video.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        video.refresh_from_db()
        self.assertFalse(video.is_published)

        response = self.client.post(
            reverse('admin:videos_video_delete', args=[video.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Video.objects.filter(pk=video.pk).exists())

    def test_youtube_link_in_admin(self):
        response = self.client.post(reverse('admin:videos_video_add'), {
            'title': 'Beekeeping on YouTube',
            'slug': 'beekeeping-on-youtube',
            'category': self.category.pk,
            'description': 'External video.',
            'video_url': 'https://youtu.be/dQw4w9WgXcQ',
            'is_published': 'on',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        video = Video.objects.get(slug='beekeeping-on-youtube')
        self.assertTrue(video.is_youtube)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PublicVideoViewTests(TestCase):
    def setUp(self):
        self.category = VideoCategory.objects.create(
            name='Beekeeping Basics',
            slug='beekeeping-basics',
            description='Start a hive from scratch.',
        )
        self.video = Video.objects.create(
            title='Starting Your First Hive',
            slug='starting-your-first-hive',
            category=self.category,
            description='A friendly guide to choosing and installing your first hive.',
            video_url='https://youtu.be/dQw4w9WgXcQ',
            featured=True,
            is_published=True,
        )
        self.related = Video.objects.create(
            title='Inspecting a Hive',
            category=self.category,
            description='What to look for during inspections.',
            video_url='https://youtu.be/dQw4w9WgXcQ',
            is_published=True,
        )
        self.hidden = Video.objects.create(
            title='Secret Internal Training',
            category=self.category,
            description='Not for the public.',
            video_url='https://youtu.be/dQw4w9WgXcQ',
            is_published=False,
        )

    def test_video_home_shows_only_published_videos(self):
        response = self.client.get(reverse('videos:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Starting Your First Hive')
        self.assertNotContains(response, 'Secret Internal Training')
        self.assertContains(response, 'Start with these')

    def test_search(self):
        response = self.client.get(reverse('videos:home'), {'q': 'inspecting'})
        self.assertContains(response, 'Inspecting a Hive')
        self.assertNotContains(response, 'Starting Your First Hive')
        self.assertNotContains(response, 'Start with these')

    def test_categories_page_hides_empty_categories(self):
        empty_category = VideoCategory.objects.create(name='Empty Topic')
        response = self.client.get(reverse('videos:categories'))
        self.assertContains(response, 'Beekeeping Basics')
        self.assertNotContains(response, empty_category.name)

    def test_category_page(self):
        response = self.client.get(self.category.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Starting Your First Hive')
        self.assertNotContains(response, 'Secret Internal Training')

    def test_detail_page_player_and_related_videos(self):
        response = self.client.get(self.video.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Starting Your First Hive')
        self.assertContains(response, 'data-video-player')
        self.assertContains(response, 'data-player-type="youtube"')
        self.assertContains(response, '/static/js/video-player.js')
        self.assertEqual(response.content.decode().count('/static/js/video-player.js'), 1)
        self.assertContains(response, 'Inspecting a Hive')
        self.assertNotContains(response, 'Secret Internal Training')

    def test_unpublished_video_detail_is_hidden(self):
        response = self.client.get(self.hidden.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_store_homepage_integration(self):
        response = self.client.get(reverse('store:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'LEARN WITH MALANDULA')
        self.assertContains(response, 'Discover the world of beekeeping, honey production and sustainable agriculture.')
        self.assertContains(response, 'Starting Your First Hive')
        self.assertContains(response, 'View All Videos')
        self.assertNotContains(response, 'Secret Internal Training')


def tearDownModule():
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
