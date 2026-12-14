import shutil
import tempfile
from datetime import time, timedelta
from io import BytesIO

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from videos.models import Video, VideoCategory

from .models import (
    Article,
    ArticleCategory,
    ArticleFormat,
    BookingStatus,
    FAQ,
    LearningSettings,
    SessionStatus,
    TrainingBooking,
    TrainingProgramme,
    TrainingSession,
    TrainingType,
    TutorialPhoto,
    TutorialStep,
)

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='malandula-learning-tests-')

def make_image(name='cover.png'):
    buffer = BytesIO()
    Image.new('RGB', (4, 4), '#164B28').save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


def make_video_category():
    return VideoCategory.objects.create(name='Learning Videos')


def make_video(category, title, published=True):
    return Video.objects.create(
        title=title,
        category=category,
        description='A short educational video.',
        video_url='https://youtu.be/dQw4w9WgXcQ',
        is_published=published,
    )


class LearningSeedTests(TestCase):
    def test_seed_creates_all_eight_categories_once(self):
        call_command('seed_learning', verbosity=0)
        call_command('seed_learning', verbosity=0)

        self.assertEqual(ArticleCategory.objects.count(), 8)
        self.assertEqual(
            list(ArticleCategory.objects.values_list('name', flat=True)),
            [
                'Introduction to Beekeeping',
                'Starting a Beekeeping Business',
                'Types of Beehives',
                'Honey Harvesting',
                'Honey Processing',
                'Beekeeping Equipment',
                'Bee Colony Management',
                'Sustainable Beekeeping',
            ],
        )
        self.assertTrue(
            ArticleCategory.objects.filter(slug='honey-harvesting').exists()
        )


class LearningModelTests(TestCase):
    def setUp(self):
        self.category = ArticleCategory.objects.create(name='Honey Harvesting')

    def test_article_slugs_are_generated_and_unique(self):
        first = Article.objects.create(
            title='Harvesting Honey',
            category=self.category,
            body='Administrator-written guidance.',
        )
        second = Article.objects.create(
            title='Harvesting Honey',
            category=self.category,
            body='Another administrator-written guide.',
        )
        self.assertEqual(first.slug, 'harvesting-honey')
        self.assertEqual(second.slug, 'harvesting-honey-2')

    def test_article_helpers_and_published_manager(self):
        article = Article.objects.create(
            title='Processing Honey',
            category=self.category,
            summary='A short summary.',
            body=('Word ' * 400).strip(),
            format='guide',
            is_published=True,
        )
        draft = Article.objects.create(
            title='Draft Guide',
            category=self.category,
            body='Not ready yet.',
        )

        self.assertEqual(article.short_summary, 'A short summary.')
        self.assertEqual(article.reading_time, 2)
        self.assertEqual(article.format_label, 'Guide')
        self.assertEqual(article.image_url, '')
        self.assertEqual(Article.published.count(), 1)
        self.assertEqual(Article.published.first(), article)
        self.assertNotIn(draft, Article.published.all())

    def test_tutorial_steps_keep_their_order(self):
        article = Article.objects.create(
            title='A Tutorial',
            category=self.category,
            body='Steps below.',
            format='tutorial',
        )
        second = TutorialStep.objects.create(
            article=article, title='Second', body='Details', order=2,
        )
        first = TutorialStep.objects.create(
            article=article, title='First', body='Details', order=1,
        )
        self.assertEqual(list(article.steps.all()), [first, second])

    def test_faq_is_published_by_default(self):
        faq = FAQ.objects.create(question='A question?', answer='An answer.')
        self.assertTrue(faq.is_published)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class LearningAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='learning-admin', email='', password='test-pass-123',
        )
        self.client.force_login(self.user)
        self.category = ArticleCategory.objects.create(name='Beekeeping Equipment')
        self.video_category = make_video_category()
        self.video = make_video(self.video_category, 'Choosing Equipment')

    def test_article_create_edit_publish_unpublish_and_delete(self):
        add_url = reverse('admin:learning_article_add')
        response = self.client.post(add_url, {
            'title': 'Choosing Your First Hive',
            'category': self.category.pk,
            'format': 'tutorial',
            'summary': 'A short introduction.',
            'body': 'Administrator-written guidance.',
            'image': make_image(),
            'video': self.video.pk,
            'order': 1,
            'featured': 'on',
            'is_published': 'on',
            'steps-TOTAL_FORMS': '1',
            'steps-INITIAL_FORMS': '0',
            'steps-MIN_NUM_FORMS': '0',
            'steps-MAX_NUM_FORMS': '1000',
            'steps-0-order': '1',
            'steps-0-title': 'Check the equipment',
            'steps-0-body': 'Look over the parts before starting.',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        article = Article.objects.get(slug='choosing-your-first-hive')
        self.assertTrue(article.is_published)
        self.assertTrue(article.featured)
        self.assertTrue(article.image.name.startswith('learning/images/'))
        self.assertEqual(article.video, self.video)
        step = article.steps.get()
        self.assertEqual(step.title, 'Check the equipment')

        change_url = reverse('admin:learning_article_change', args=[article.pk])
        response = self.client.get(change_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'View image')
        self.assertContains(response, 'View attached video')

        response = self.client.post(change_url, {
            'title': 'Choosing Your First Hive (Updated)',
            'slug': article.slug,
            'category': self.category.pk,
            'format': 'guide',
            'summary': 'An updated introduction.',
            'body': 'Updated administrator-written guidance.',
            'image': '',
            'video': self.video.pk,
            'order': 2,
            'is_published': 'on',
            'steps-TOTAL_FORMS': '1',
            'steps-INITIAL_FORMS': '1',
            'steps-MIN_NUM_FORMS': '0',
            'steps-MAX_NUM_FORMS': '1000',
            'steps-0-id': step.pk,
            'steps-0-order': '1',
            'steps-0-title': 'Inspect the equipment',
            'steps-0-body': 'Check each part carefully.',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        article.refresh_from_db()
        step.refresh_from_db()
        self.assertEqual(article.title, 'Choosing Your First Hive (Updated)')
        self.assertEqual(article.format, 'guide')
        self.assertEqual(step.title, 'Inspect the equipment')

        changelist_url = reverse('admin:learning_article_changelist')
        response = self.client.post(changelist_url, {
            'action': 'unpublish_articles',
            '_selected_action': [article.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        article.refresh_from_db()
        self.assertFalse(article.is_published)

        response = self.client.post(changelist_url, {
            'action': 'publish_articles',
            '_selected_action': [article.pk],
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        article.refresh_from_db()
        self.assertTrue(article.is_published)

        response = self.client.post(
            reverse('admin:learning_article_delete', args=[article.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())
        self.assertFalse(TutorialStep.objects.filter(pk=step.pk).exists())

    def test_category_and_faq_admin_crud(self):
        response = self.client.post(reverse('admin:learning_articlecategory_add'), {
            'name': 'Sustainable Beekeeping',
            'slug': 'sustainable-beekeeping',
            'description': 'Long-term beekeeping topics.',
            'icon': 'fa-solid fa-leaf',
            'order': 1,
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        new_category = ArticleCategory.objects.get(slug='sustainable-beekeeping')

        response = self.client.post(reverse('admin:learning_faq_add'), {
            'question': 'Where can I find supplies?',
            'answer': 'Visit our shop page.',
            'category': new_category.pk,
            'order': 1,
            'is_published': 'on',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        faq = FAQ.objects.get(question='Where can I find supplies?')

        response = self.client.post(
            reverse('admin:learning_faq_change', args=[faq.pk]),
            {
                'question': 'Where can I find beekeeping supplies?',
                'answer': 'Visit our shop page or contact us.',
                'category': new_category.pk,
                'order': 2,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        faq.refresh_from_db()
        self.assertEqual(faq.question, 'Where can I find beekeeping supplies?')
        self.assertFalse(faq.is_published)

        self.assertEqual(
            self.client.get(reverse('admin:learning_articlecategory_changelist')).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('admin:learning_faq_changelist')).status_code,
            200,
        )

        response = self.client.post(
            reverse('admin:learning_faq_delete', args=[faq.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(FAQ.objects.filter(pk=faq.pk).exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class LearningPublicViewTests(TestCase):
    def setUp(self):
        self.harvesting = ArticleCategory.objects.create(
            name='Honey Harvesting', slug='honey-harvesting'
        )
        self.equipment = ArticleCategory.objects.create(
            name='Beekeeping Equipment', slug='beekeeping-equipment'
        )
        video_category = make_video_category()
        self.video = make_video(video_category, 'Watch a Harvest', published=True)
        self.hidden_video = make_video(video_category, 'Internal Training', published=False)

        self.article = Article.objects.create(
            title='Harvesting Guide',
            slug='harvesting-guide',
            category=self.harvesting,
            summary='A short summary.',
            body='Administrator-written article body.',
            format='guide',
            video=self.video,
            featured=True,
            is_published=True,
        )
        self.tutorial = Article.objects.create(
            title='Step-by-step Harvest',
            slug='step-by-step-harvest',
            category=self.harvesting,
            body='Tutorial introduction.',
            format='tutorial',
            is_published=True,
        )
        TutorialStep.objects.create(
            article=self.tutorial, title='Prepare', body='Get ready.', order=1,
        )
        TutorialStep.objects.create(
            article=self.tutorial, title='Collect', body='Collect carefully.', order=2,
        )
        self.draft = Article.objects.create(
            title='Unpublished Draft',
            slug='unpublished-draft',
            category=self.equipment,
            body='Hidden from visitors.',
        )
        self.hidden_video_article = Article.objects.create(
            title='Public Guide With Hidden Video',
            slug='public-guide-with-hidden-video',
            category=self.equipment,
            body='Public text only.',
            is_published=True,
            video=self.hidden_video,
        )
        self.faq = FAQ.objects.create(
            question='How do I get started?',
            answer='Read the beginner articles.',
            category=self.harvesting,
            is_published=True,
        )
        self.hidden_faq = FAQ.objects.create(
            question='Internal question?',
            answer='Internal answer.',
            is_published=False,
        )

    def test_learning_home(self):
        response = self.client.get(reverse('learning:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Beekeeping Learning Centre')
        self.assertContains(response, self.harvesting.name)
        self.assertContains(response, self.equipment.name)
        self.assertContains(response, self.article.title)
        self.assertContains(response, self.tutorial.title)
        self.assertContains(response, 'Watch a Harvest')
        self.assertContains(response, self.faq.question)
        self.assertNotContains(response, self.draft.title)
        self.assertNotContains(response, self.hidden_video.title)
        self.assertNotContains(response, self.hidden_faq.question)

    def test_article_list_hides_drafts_and_supports_search(self):
        response = self.client.get(reverse('learning:articles'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.article.title)
        self.assertContains(response, self.tutorial.title)
        self.assertNotContains(response, self.draft.title)

        response = self.client.get(reverse('learning:articles'), {'q': 'harvesting guide'})
        self.assertContains(response, self.article.title)
        self.assertNotContains(response, self.tutorial.title)

    def test_article_list_pagination(self):
        for number in range(12):
            Article.objects.create(
                title=f'Extra Article {number:02d}',
                category=self.equipment,
                body='More administrator-written content.',
                is_published=True,
            )
        first_page = self.client.get(reverse('learning:articles'))
        self.assertContains(first_page, 'Extra Article 11')
        self.assertNotContains(first_page, 'Extra Article 00')
        second_page = self.client.get(reverse('learning:articles'), {'page': 2})
        self.assertContains(second_page, 'Extra Article 00')

    def test_tutorials_and_category_pages(self):
        tutorials = self.client.get(reverse('learning:tutorials'))
        self.assertContains(tutorials, self.tutorial.title)
        self.assertNotContains(tutorials, self.article.title)

        category_page = self.client.get(self.harvesting.get_absolute_url())
        self.assertContains(category_page, self.article.title)
        self.assertContains(category_page, self.tutorial.title)
        self.assertNotContains(category_page, self.hidden_video_article.title)

        missing = self.client.get(
            reverse('learning:category', args=['does-not-exist'])
        )
        self.assertEqual(missing.status_code, 404)

    def test_article_detail_shows_steps_and_published_video(self):
        response = self.client.get(self.tutorial.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tutorial introduction.')
        self.assertContains(response, 'Prepare')
        self.assertContains(response, 'Collect')
        self.assertLess(
            response.content.decode().index('Prepare'),
            response.content.decode().index('Collect'),
        )

        with_video = self.client.get(self.article.get_absolute_url())
        self.assertContains(with_video, 'data-video-player')
        self.assertContains(with_video, 'data-player-type="youtube"')
        self.assertEqual(
            with_video.content.decode().count('/static/js/video-player.js'), 1
        )

        draft_page = self.client.get(self.draft.get_absolute_url())
        self.assertEqual(draft_page.status_code, 404)

    def test_unpublished_attached_video_is_hidden(self):
        response = self.client.get(self.hidden_video_article.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Public Guide With Hidden Video')
        self.assertNotContains(response, 'Internal Training')
        self.assertNotContains(response, 'data-video-player')

    def test_faq_page_shows_only_published_answers(self):
        response = self.client.get(reverse('learning:faq'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.faq.question)
        self.assertContains(response, 'Read the beginner articles.')
        self.assertNotContains(response, self.hidden_faq.question)

    def test_navigation_links(self):
        learning_page = self.client.get(reverse('learning:home'))
        learning_html = learning_page.content.decode()
        self.assertIn(' href="/learning/"', learning_html)
        self.assertIn('Learning Centre', learning_html)
        self.assertIn('nav-link active" href="/learning/"', learning_html)
        self.assertNotIn('nav-link active" href="/"', learning_html)

        store_page = self.client.get(reverse('store:home'))
        store_html = store_page.content.decode()
        self.assertIn('Learning Centre', store_html)
        self.assertIn(' href="/learning/"', store_html)
        self.assertIn('nav-link active" href="/"', store_html)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class LearningCentreNewPagesTests(TestCase):
    def setUp(self):
        self.category = ArticleCategory.objects.create(
            name='Honey Harvesting', slug='honey-harvesting'
        )
        self.programme = TrainingProgramme.objects.create(
            name='Beginner Beekeeping',
            slug='beginner-beekeeping',
            category=self.category,
            description='Learn how to start and manage your first hive.',
            learning_objectives='Set up a hive\nInspect a colony',
            requirements='Bring your own gloves\nWear old clothes',
            duration='One day',
            location='Dwangwa',
            is_published=True,
            is_available=True,
        )
        self.session = TrainingSession.objects.create(
            programme=self.programme,
            title='Saturday Intro Session',
            date=timezone.localdate() + timedelta(days=5),
            start_time=time(9, 0),
            end_time=time(12, 0),
            location='Malandula Apiary',
            max_participants=5,
        )
        self.material = Article.objects.create(
            title='Hive Checklist',
            category=self.category,
            body='A written guide.',
            format='guide',
            is_published=True,
        )
        self.tutorial = Article.objects.create(
            title='Inspect a Hive',
            category=self.category,
            body='A step-by-step tutorial.',
            format='tutorial',
            is_published=True,
        )
        self.draft_material = Article.objects.create(
            title='Internal Draft Material',
            category=self.category,
            body='Not for visitors.',
            format='guide',
        )

    def test_all_learning_centre_pages_render(self):
        for name in (
            'home', 'materials', 'articles', 'tutorials', 'programmes',
            'sessions', 'book', 'booking_status', 'faq',
        ):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(reverse(f'learning:{name}')).status_code, 200
                )

        programme_page = self.client.get(self.programme.get_absolute_url())
        self.assertEqual(programme_page.status_code, 200)
        self.assertContains(programme_page, 'Beginner Beekeeping')
        self.assertContains(programme_page, 'Set up a hive')
        self.assertContains(programme_page, 'Saturday Intro Session')

        sessions_page = self.client.get(reverse('learning:sessions'))
        self.assertContains(sessions_page, 'Saturday Intro Session')

    def test_materials_and_tutorials_only_show_published_matching_formats(self):
        materials = self.client.get(reverse('learning:materials'))
        self.assertContains(materials, 'Hive Checklist')
        self.assertNotContains(materials, 'Inspect a Hive')
        self.assertNotContains(materials, 'Internal Draft Material')

        tutorials = self.client.get(reverse('learning:tutorials'))
        self.assertContains(tutorials, 'Inspect a Hive')
        self.assertNotContains(tutorials, 'Hive Checklist')
        self.assertNotContains(tutorials, 'Internal Draft Material')

    def test_tutorial_photos_and_related_videos_respect_publication(self):
        video_category = make_video_category()
        public_video = make_video(video_category, 'Hive Inspection Video')
        draft_video = make_video(video_category, 'Unreleased Footage', published=False)
        TutorialPhoto.objects.create(
            article=self.tutorial,
            image=make_image('frame-photo.png'),
            caption='Frame inspection close-up',
            order=1,
        )
        self.tutorial.videos.add(public_video, draft_video)

        response = self.client.get(self.tutorial.get_absolute_url())
        self.assertContains(response, 'Frame inspection close-up')
        self.assertContains(response, 'Hive Inspection Video')
        self.assertNotContains(response, 'Unreleased Footage')

    def test_programme_helpers_session_capacity_and_validation(self):
        self.assertEqual(
            self.programme.objectives_list, ['Set up a hive', 'Inspect a colony']
        )
        self.assertEqual(self.session.available_seats, 5)
        self.assertTrue(self.session.is_bookable)

        invalid = TrainingSession(
            programme=self.programme,
            title='Invalid Times',
            date=timezone.localdate() + timedelta(days=6),
            start_time=time(14, 0),
            end_time=time(13, 0),
            location='Malandula Apiary',
            max_participants=2,
        )
        with self.assertRaises(ValidationError):
            invalid.full_clean()

        self.session.booking_deadline = timezone.now() - timedelta(hours=1)
        self.assertFalse(self.session.is_bookable)


class TrainingBookingFlowTests(TestCase):
    def setUp(self):
        self.category = ArticleCategory.objects.create(
            name='Beekeeping Equipment', slug='beekeeping-equipment'
        )
        self.programme = TrainingProgramme.objects.create(
            name='Practical Hive Building',
            slug='practical-hive-building',
            category=self.category,
            description='Build and maintain a strong hive.',
            learning_objectives='Build a hive\nMaintain equipment',
            duration='One day',
            training_type=TrainingType.PHYSICAL,
            location='Malandula Workshop',
        )
        self.session = TrainingSession.objects.create(
            programme=self.programme,
            title='Workshop One',
            date=timezone.localdate() + timedelta(days=7),
            start_time=time(8, 30),
            end_time=time(15, 0),
            location='Malandula Workshop',
            max_participants=5,
        )
        LearningSettings.objects.update_or_create(
            pk=1,
            defaults={
                'require_booking_approval': False,
                'email_notifications_enabled': False,
            },
        )

    def payload(self, session=None, **overrides):
        session = session or self.session
        data = {
            'full_name': 'Alice Banda',
            'phone': '0888123456',
            'email': 'alice@example.com',
            'programme': self.programme.pk,
            'session': session.pk,
            'preferred_date': session.date.isoformat(),
            'preferred_time': session.start_time.strftime('%H:%M'),
            'participants': 1,
            'training_type': TrainingType.PHYSICAL,
            'location': session.location,
            'additional_information': 'Please call before arrival.',
        }
        data.update(overrides)
        return data

    def test_guest_booking_confirmation_and_website_notice(self):
        response = self.client.post(reverse('learning:book'), self.payload())
        self.assertEqual(response.status_code, 302)
        booking = TrainingBooking.objects.get()
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)
        self.assertTrue(booking.reference.startswith('MLD-'))
        self.assertEqual(
            response.url,
            reverse('learning:booking_confirmation', args=[booking.reference]),
        )

        confirmation = self.client.get(response.url)
        self.assertContains(confirmation, booking.reference)
        self.assertContains(confirmation, 'Confirmed')
        self.assertContains(confirmation, 'Saved on this website')
        self.assertNotContains(confirmation, 'Alice Banda')
        self.assertNotContains(confirmation, '0888123456')
        self.assertNotContains(confirmation, 'alice@example.com')

        website_notice = booking.notifications.get(channel='website')
        self.assertEqual(website_notice.kind, 'received')
        self.assertIn('Saved on this website', website_notice.delivery_note)
        self.assertFalse(booking.notifications.filter(channel='email').exists())

        self.session.refresh_from_db()
        self.assertEqual(self.session.seats_taken, 1)
        self.assertEqual(self.session.available_seats, 4)

    def test_overbooking_is_rejected(self):
        self.session.max_participants = 1
        self.session.save()
        first = self.client.post(reverse('learning:book'), self.payload())
        self.assertEqual(first.status_code, 302)

        second = self.client.post(reverse('learning:book'), self.payload(
            full_name='Second Person', phone='0999000002',
        ))
        self.assertEqual(second.status_code, 200)
        self.assertContains(second, 'not enough places left')
        self.assertEqual(TrainingBooking.objects.count(), 1)

    def test_recent_duplicate_booking_is_rejected(self):
        first = self.client.post(reverse('learning:book'), self.payload())
        self.assertEqual(first.status_code, 302)

        duplicate = self.client.post(reverse('learning:book'), self.payload(
            full_name='Alice Banda Again',
        ))
        self.assertEqual(duplicate.status_code, 200)
        self.assertContains(duplicate, 'just submitted with this number')
        self.assertEqual(TrainingBooking.objects.count(), 1)

    def test_pending_booking_can_be_approved_by_admin(self):
        LearningSettings.objects.update_or_create(
            pk=1, defaults={'require_booking_approval': True}
        )
        response = self.client.post(reverse('learning:book'), self.payload())
        booking = TrainingBooking.objects.get()
        self.assertEqual(booking.status, BookingStatus.PENDING)
        self.assertContains(
            self.client.get(response.url), 'Pending approval'
        )

        staff = get_user_model().objects.create_superuser(
            username='booking-admin', email='', password='test-pass-123'
        )
        self.client.force_login(staff)
        self.client.post(reverse('admin:learning_trainingbooking_changelist'), {
            'action': 'approve_bookings',
            '_selected_action': [booking.pk],
        }, follow=True)

        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)
        self.assertTrue(
            booking.notifications.filter(kind='approved', channel='website').exists()
        )

    def test_booking_status_lookup_matches_reference_and_phone_privately(self):
        booking = TrainingBooking.objects.create(
            session=self.session,
            full_name='Secret Person',
            phone='0888123456',
            email='secret@example.com',
            preferred_date=self.session.date,
            preferred_time=self.session.start_time,
            participants=2,
            location=self.session.location,
            status=BookingStatus.CONFIRMED,
        )
        lookup_url = reverse('learning:booking_status')

        wrong = self.client.post(lookup_url, {
            'reference': booking.reference,
            'phone': '0999000000',
        })
        self.assertContains(wrong, 'No booking matched')
        self.assertNotContains(wrong, 'Secret Person')
        self.assertNotContains(wrong, 'secret@example.com')

        right = self.client.post(lookup_url, {
            'reference': booking.reference.lower(),
            'phone': '0888 123 456',
        })
        self.assertContains(right, booking.reference)
        self.assertContains(right, 'Confirmed')
        self.assertNotContains(right, 'Secret Person')
        self.assertNotContains(right, '0888123456')
        self.assertNotContains(right, 'secret@example.com')

    def test_rescheduling_and_cancellation_create_website_notices(self):
        booking = TrainingBooking.objects.create(
            session=self.session,
            full_name='Notice Person',
            phone='0999123456',
            preferred_date=self.session.date,
            preferred_time=self.session.start_time,
            participants=1,
            location=self.session.location,
            status=BookingStatus.CONFIRMED,
        )

        self.session.date = timezone.localdate() + timedelta(days=9)
        self.session.save()
        self.assertTrue(
            booking.notifications.filter(kind='rescheduled', channel='website').exists()
        )

        self.session.status = SessionStatus.CANCELLED
        self.session.save()
        self.assertTrue(
            booking.notifications.filter(kind='cancelled', channel='website').exists()
        )

    @override_settings(
        EMAIL_NOTIFICATIONS_ENABLED=True,
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    )
    def test_email_notice_records_a_real_send_result(self):
        from django.core import mail

        mail.outbox = []
        LearningSettings.objects.update_or_create(
            pk=1, defaults={'email_notifications_enabled': True}
        )
        response = self.client.post(reverse('learning:book'), self.payload())
        booking = TrainingBooking.objects.get()
        email_notice = booking.notifications.get(channel='email')
        self.assertTrue(email_notice.email_sent)
        self.assertEqual(email_notice.delivery_note, 'Email sent successfully.')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(response.status_code, 302)

    def test_admin_learning_pages_are_staff_only(self):
        booking = TrainingBooking.objects.create(
            session=self.session,
            full_name='Dashboard Person',
            phone='0999888777',
            preferred_date=self.session.date,
            preferred_time=self.session.start_time,
            participants=1,
            location=self.session.location,
        )
        anonymous = Client()
        self.assertEqual(
            anonymous.get(reverse('admin-learning-overview')).status_code, 302
        )

        staff = get_user_model().objects.create_superuser(
            username='dashboard-admin', email='', password='test-pass-123'
        )
        self.client.force_login(staff)
        for name in (
            'admin-learning-overview', 'admin-learning-bookings',
            'admin-learning-reports', 'admin-learning-notifications',
        ):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

        export = self.client.get(reverse('admin-learning-bookings-export'))
        self.assertEqual(export.status_code, 200)
        self.assertIn(booking.reference, export.content.decode())


def tearDownModule():
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
