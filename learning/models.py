import os
import re
import secrets
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from victory.images import (
    build_pending_variants,
    optimise_image_field,
    responsive_srcset,
)
from videos.models import Video

from .validators import validate_learning_document, validate_learning_image


class ArticleCategory(models.Model):
    """A learning topic, such as Honey Harvesting or Beehive Management."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, default='fa-solid fa-book-open')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Learning category'
        verbose_name_plural = 'Learning categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('learning:category', args=[self.slug])

    @property
    def published_count(self):
        return self.articles.filter(is_published=True).count()


class PublishedArticleManager(models.Manager):
    """Only articles safe to show to website visitors."""

    def get_queryset(self):
        return super().get_queryset().filter(is_published=True)


class ArticleFormat(models.TextChoices):
    ARTICLE = 'article', 'Article'
    TUTORIAL = 'tutorial', 'Step-by-step tutorial'
    GUIDE = 'guide', 'Guide'


class DifficultyLevel(models.TextChoices):
    BEGINNER = 'beginner', 'Beginner'
    INTERMEDIATE = 'intermediate', 'Intermediate'
    ADVANCED = 'advanced', 'Advanced'


class TrainingType(models.TextChoices):
    PHYSICAL = 'physical', 'Physical training'
    ONLINE = 'online', 'Online training'
    FIELD = 'field', 'Practical field training'
    WORKSHOP = 'workshop', 'Workshop'


class SessionStatus(models.TextChoices):
    SCHEDULED = 'scheduled', 'Scheduled'
    FULLY_BOOKED = 'fully_booked', 'Fully Booked'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class BookingStatus(models.TextChoices):
    PENDING = 'pending', 'Pending approval'
    CONFIRMED = 'confirmed', 'Confirmed'
    REJECTED = 'rejected', 'Rejected'
    CANCELLED = 'cancelled', 'Cancelled'
    ATTENDED = 'attended', 'Attended'


BOOKING_ACTIVE_STATUSES = (
    BookingStatus.PENDING,
    BookingStatus.CONFIRMED,
    BookingStatus.ATTENDED,
)
SESSION_OPEN_STATUSES = (SessionStatus.SCHEDULED, SessionStatus.FULLY_BOOKED)


class Article(models.Model):
    """Administrator-written learning content for the learning centre.

    This is the single concrete content table used by both learning materials
    and tutorials. The ``LearningMaterial`` and ``Tutorial`` proxy models below
    give administrators dedicated management screens without duplicating data.
    """

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.ForeignKey(
        ArticleCategory,
        related_name='articles',
        on_delete=models.PROTECT,
    )
    format = models.CharField(
        max_length=20,
        choices=ArticleFormat.choices,
        default=ArticleFormat.ARTICLE,
    )
    summary = models.TextField(blank=True)
    body = models.TextField()
    image = models.ImageField(
        upload_to='learning/images/',
        blank=True,
        null=True,
        validators=[validate_learning_image],
        width_field='image_width',
        height_field='image_height',
        help_text='Optional cover image (maximum 5 MB).',
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    document = models.FileField(
        upload_to='learning/documents/',
        blank=True,
        null=True,
        validators=[validate_learning_document],
        help_text=(
            'Optional downloadable PDF or approved learning resource '
            '(maximum 15 MB). Only published materials are downloadable.'
        ),
    )
    author = models.CharField(
        max_length=120,
        blank=True,
        help_text='Leave blank to show Malandula Enterprise as the author.',
    )
    published_at = models.DateTimeField(blank=True, null=True)
    duration = models.CharField(
        max_length=40,
        blank=True,
        help_text='Estimated learning duration, for example "45 minutes".',
    )
    difficulty = models.CharField(
        max_length=20,
        choices=DifficultyLevel.choices,
        default=DifficultyLevel.BEGINNER,
        blank=True,
    )
    videos = models.ManyToManyField(
        Video,
        related_name='learning_materials',
        blank=True,
        limit_choices_to={'is_published': True},
        help_text='Optional supporting videos from the Videos app. Drafts are never shown publicly.',
    )
    video = models.ForeignKey(
        Video,
        related_name='learning_articles',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        help_text='Optional video from the Videos app. Only published videos appear on the live article page.',
    )
    featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    published = PublishedArticleManager()

    class Meta:
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(fields=['is_published', 'featured']),
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = (
            self.image.name if self.image and self.image._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'image')
        if not self.slug:
            base_slug = slugify(self.title) or 'article'
            slug = base_slug
            counter = 2
            while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)
        build_pending_variants(self, 'image')

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('learning:article_detail', args=[self.slug])

    @property
    def short_summary(self):
        text = ' '.join((self.summary or self.body).split())
        if len(text) <= 160:
            return text
        return text[:157].rsplit(' ', 1)[0] + '...'

    @property
    def reading_time(self):
        minutes = max(1, round(len(self.body.split()) / 200))
        return minutes

    @property
    def format_label(self):
        return self.get_format_display()

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return ''

    @property
    def image_srcset(self):
        return responsive_srcset(self.image)

    @property
    def image_sizes(self):
        return '(max-width: 575px) 100vw, (max-width: 991px) 50vw, 33vw'

    @property
    def document_url(self):
        return self.document.url if self.document else ''

    @property
    def document_name(self):
        return os.path.basename(self.document.name) if self.document else ''

    @property
    def author_name(self):
        return self.author or 'Malandula Enterprise'

    @property
    def display_published_at(self):
        return self.published_at or self.created_at

    # Friendly aliases used by the Learning Material and Tutorial interfaces.
    # These are properties, not fields, so no duplicate database columns are
    # created and the existing Article table stays the single source of truth.
    @property
    def description(self):
        return self.short_summary

    @property
    def content(self):
        return self.body

    @property
    def cover_image(self):
        return self.image

    @property
    def uploaded_document(self):
        return self.document

    @property
    def publication_date(self):
        return self.display_published_at

    @property
    def created(self):
        return self.created_at

    @property
    def updated(self):
        return self.updated_at

    def public_videos(self):
        """Supporting videos that are safe to render on a public page."""
        return list(self.videos.filter(is_published=True).select_related('category'))


class LearningMaterialManager(models.Manager):
    """Written learning resources, excluding step-by-step tutorials."""

    def get_queryset(self):
        return super().get_queryset().exclude(format=ArticleFormat.TUTORIAL)


class LearningMaterial(Article):
    """Admin-facing name for written learning resources.

    A proxy model reuses the Article table, so there is no duplicate content,
    no second slug sequence and no risk of the two views drifting apart.
    """

    class Meta:
        proxy = True
        verbose_name = 'Learning material'
        verbose_name_plural = 'Learning materials'
        ordering = ['order', '-created_at']

    objects = LearningMaterialManager()


class TutorialManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(format=ArticleFormat.TUTORIAL)


class Tutorial(Article):
    """Admin-facing name for step-by-step tutorials."""

    class Meta:
        proxy = True
        verbose_name = 'Tutorial'
        verbose_name_plural = 'Tutorials'
        ordering = ['order', '-created_at']

    objects = TutorialManager()

    def save(self, *args, **kwargs):
        self.format = ArticleFormat.TUTORIAL
        super().save(*args, **kwargs)


class TutorialStep(models.Model):
    """One ordered step in a step-by-step tutorial."""

    article = models.ForeignKey(
        Article,
        related_name='steps',
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=160)
    body = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = 'Tutorial step'
        verbose_name_plural = 'Tutorial steps'

    def __str__(self):
        return f'{self.order}: {self.title}'


class TutorialPhoto(models.Model):
    """A supporting photograph attached to a tutorial."""

    article = models.ForeignKey(
        Article,
        related_name='photos',
        on_delete=models.CASCADE,
    )
    image = models.ImageField(
        upload_to='learning/tutorials/photos/',
        validators=[validate_learning_image],
        width_field='image_width',
        height_field='image_height',
        help_text='Supporting photograph for this tutorial (maximum 5 MB).',
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    caption = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = 'Tutorial photograph'
        verbose_name_plural = 'Tutorial photographs'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = (
            self.image.name if self.image and self.image._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'image')
        super().save(*args, **kwargs)
        build_pending_variants(self, 'image')

    def __str__(self):
        return self.caption or f'Photograph {self.order}'

    @property
    def image_url(self):
        return self.image.url if self.image else ''

    @property
    def image_srcset(self):
        return responsive_srcset(self.image)

    @property
    def image_sizes(self):
        return '(max-width: 575px) 100vw, (max-width: 991px) 50vw, 33vw'


class FAQ(models.Model):
    """An administrator-managed frequently asked question and answer."""

    question = models.CharField(max_length=240)
    answer = models.TextField()
    category = models.ForeignKey(
        ArticleCategory,
        related_name='faqs',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'question']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class LearningSettings(models.Model):
    """Site-wide learning and booking preferences (one editable record)."""

    require_booking_approval = models.BooleanField(
        default=True,
        help_text='When enabled, new bookings start as pending and need staff approval.',
    )
    email_notifications_enabled = models.BooleanField(
        default=False,
        help_text=(
            'Only enable after configuring a real email backend. Website '
            'notifications are always saved, even when this is off.'
        ),
    )
    send_approaching_session_notices = models.BooleanField(default=True)
    approaching_days = models.PositiveIntegerField(
        default=2,
        help_text='How many days before a session to create an "approaching" notice.',
    )
    contact_note = models.TextField(
        blank=True,
        help_text='Extra contact guidance shown on booking confirmation pages.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Learning settings'
        verbose_name_plural = 'Learning settings'

    def __str__(self):
        return 'Learning and booking settings'

    @classmethod
    def current(cls):
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings


class PublishedProgrammeManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_published=True, is_available=True)


class TrainingProgramme(models.Model):
    """A training course visitors can learn about and book into."""

    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    category = models.ForeignKey(
        ArticleCategory,
        related_name='programmes',
        on_delete=models.PROTECT,
    )
    description = models.TextField()
    image = models.ImageField(
        upload_to='learning/programmes/',
        blank=True,
        null=True,
        validators=[validate_learning_image],
        width_field='image_width',
        height_field='image_height',
        help_text='Programme photograph, ideally around 900 × 600 pixels (maximum 5 MB).',
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    learning_objectives = models.TextField(
        help_text='One learning objective per line.',
    )
    duration = models.CharField(
        max_length=80,
        help_text='For example: "One day" or "Three sessions of two hours".',
    )
    training_type = models.CharField(
        max_length=20,
        choices=TrainingType.choices,
        default=TrainingType.PHYSICAL,
    )
    requirements = models.TextField(
        blank=True,
        help_text='What participants should bring or know beforehand.',
    )
    location = models.CharField(max_length=180, blank=True)
    is_available = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    available = PublishedProgrammeManager()

    class Meta:
        ordering = ['-featured', 'name']
        verbose_name = 'Training programme'
        verbose_name_plural = 'Training programmes'
        indexes = [
            models.Index(fields=['is_published', 'is_available']),
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = (
            self.image.name if self.image and self.image._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'image')
        if not self.slug:
            base_slug = slugify(self.name) or 'training-programme'
            slug = base_slug
            counter = 2
            while TrainingProgramme.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        build_pending_variants(self, 'image')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('learning:programme_detail', args=[self.slug])

    @property
    def image_url(self):
        return self.image.url if self.image else ''

    @property
    def image_srcset(self):
        return responsive_srcset(self.image)

    @property
    def image_sizes(self):
        return '(max-width: 575px) 100vw, (max-width: 991px) 50vw, 33vw'

    @property
    def objectives_list(self):
        return [line.strip() for line in self.learning_objectives.splitlines() if line.strip()]

    @property
    def requirements_list(self):
        return [line.strip() for line in self.requirements.splitlines() if line.strip()]

    def upcoming_sessions(self):
        return self.sessions.filter(
            date__gte=timezone.localdate(),
            status__in=SESSION_OPEN_STATUSES,
        ).order_by('date', 'start_time')


class TrainingSession(models.Model):
    """An administrator-controlled date and time for a training programme."""

    programme = models.ForeignKey(
        TrainingProgramme,
        related_name='sessions',
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=180)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=180)
    max_participants = models.PositiveIntegerField(
        default=12,
        validators=[MinValueValidator(1)],
    )
    booking_deadline = models.DateTimeField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=SessionStatus.choices,
        default=SessionStatus.SCHEDULED,
    )
    additional_instructions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time']
        verbose_name = 'Training session'
        verbose_name_plural = 'Training sessions'
        indexes = [
            models.Index(fields=['date', 'status']),
        ]

    def __str__(self):
        return f'{self.title} — {self.date:%d %b %Y}'

    def clean(self):
        super().clean()
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after the start time.'})
        if self.max_participants and self.max_participants < 1:
            raise ValidationError({'max_participants': 'A session needs at least one place.'})
        if self.booking_deadline and self.date and self.booking_deadline.date() > self.date:
            raise ValidationError({
                'booking_deadline': 'The booking deadline cannot be after the session date.',
            })
        if (
            self.date
            and self.date < timezone.localdate()
            and self.status in SESSION_OPEN_STATUSES
            and not self._state.adding
        ):
            raise ValidationError({'date': 'Choose today or a future date for an open session.'})
        if self.pk and self.max_participants < self.seats_taken:
            raise ValidationError({
                'max_participants': (
                    'Capacity cannot be lower than the number of participants already booked.'
                ),
            })

    @property
    def seats_taken(self):
        return self.bookings.filter(status__in=BOOKING_ACTIVE_STATUSES).aggregate(
            total=models.Sum('participants')
        )['total'] or 0

    @property
    def available_seats(self):
        return max(0, self.max_participants - self.seats_taken)

    @property
    def is_bookable(self):
        now = timezone.now()
        deadline_passed = (
            self.booking_deadline is not None and self.booking_deadline <= now
        )
        return (
            self.status in SESSION_OPEN_STATUSES
            and self.date >= timezone.localdate()
            and not deadline_passed
            and self.available_seats > 0
            and self.programme.is_published
            and self.programme.is_available
        )

    @property
    def status_label(self):
        return self.get_status_display()

    def sync_capacity_status(self):
        """Keep Fully Booked/Scheduled in step with real seat availability."""
        if self.status not in SESSION_OPEN_STATUSES:
            return False
        if self.available_seats <= 0 and self.status != SessionStatus.FULLY_BOOKED:
            self.status = SessionStatus.FULLY_BOOKED
            self.save(update_fields=['status', 'updated_at'])
            return True
        if self.available_seats > 0 and self.status == SessionStatus.FULLY_BOOKED:
            self.status = SessionStatus.SCHEDULED
            self.save(update_fields=['status', 'updated_at'])
            return True
        return False


def generate_booking_reference():
    """Return a short, human-readable and effectively unique reference."""
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    suffix = ''.join(secrets.choice(alphabet) for _ in range(6))
    return f'MLD-{timezone.localdate():%Y%m%d}-{suffix}'


class TrainingBooking(models.Model):
    """A guest booking for a scheduled training session."""

    reference = models.CharField(max_length=24, unique=True, editable=False, db_index=True)
    session = models.ForeignKey(
        TrainingSession,
        related_name='bookings',
        on_delete=models.CASCADE,
    )
    full_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    preferred_date = models.DateField()
    preferred_time = models.TimeField(blank=True, null=True)
    participants = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    training_type = models.CharField(
        max_length=20,
        choices=TrainingType.choices,
        default=TrainingType.PHYSICAL,
    )
    location = models.CharField(max_length=180, blank=True)
    additional_information = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING,
    )
    admin_notes = models.TextField(
        blank=True,
        help_text='Private staff notes. Never shown on public confirmation pages.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Training booking'
        verbose_name_plural = 'Training bookings'
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['phone', 'created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.reference:
            while True:
                reference = generate_booking_reference()
                if not TrainingBooking.objects.filter(reference=reference).exists():
                    self.reference = reference
                    break
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        self.phone = normalize_phone(self.phone)
        if not re.fullmatch(r'\+?\d{7,15}', self.phone):
            raise ValidationError({
                'phone': 'Enter a valid phone number with 7 to 15 digits.',
            })
        if self.preferred_date and self.preferred_date < timezone.localdate():
            raise ValidationError({'preferred_date': 'Choose today or a future date.'})
        if self.participants and self.participants > 50:
            raise ValidationError({
                'participants': 'For larger groups, please contact us directly.',
            })
        if self.session_id and self.participants:
            queryset = TrainingBooking.objects.filter(
                session=self.session,
                status__in=BOOKING_ACTIVE_STATUSES,
            )
            if self.pk:
                queryset = queryset.exclude(pk=self.pk)
            taken = queryset.aggregate(total=models.Sum('participants'))['total'] or 0
            if taken + self.participants > self.session.max_participants:
                raise ValidationError({
                    'participants': (
                        'There are not enough places left for this session. '
                        'Please choose another session or fewer participants.'
                    ),
                })

    def __str__(self):
        return f'{self.reference} — {self.full_name}'

    @property
    def programme(self):
        return self.session.programme

    @property
    def status_label(self):
        return self.get_status_display()

    @property
    def is_active(self):
        return self.status in BOOKING_ACTIVE_STATUSES

    def lookup_notifications(self):
        return self.notifications.filter(channel='website').order_by('-created_at')


def normalize_phone(value):
    """Normalise local and international phone numbers for duplicate checks."""
    return re.sub(r'[\s()-]', '', str(value or '')).strip()


def find_recent_duplicate(session, phone, within_minutes=30, exclude_pk=None):
    """Stop the same person sending the same booking twice in a short window."""
    if not session or not phone:
        return None
    queryset = TrainingBooking.objects.filter(
        session=session,
        phone=normalize_phone(phone),
        created_at__gte=timezone.now() - timedelta(minutes=within_minutes),
    )
    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)
    return queryset.first()


class TrainingNotification(models.Model):
    """A customer-facing learning notification with honest delivery status."""

    class Kind(models.TextChoices):
        RECEIVED = 'received', 'Booking received'
        APPROVED = 'approved', 'Booking approved'
        REJECTED = 'rejected', 'Booking rejected'
        CANCELLED = 'cancelled', 'Booking cancelled'
        RESCHEDULED = 'rescheduled', 'Session rescheduled'
        APPROACHING = 'approaching', 'Session approaching'
        COMPLETED = 'completed', 'Session completed'

    class Channel(models.TextChoices):
        WEBSITE = 'website', 'Website'
        EMAIL = 'email', 'Email'

    booking = models.ForeignKey(
        TrainingBooking,
        related_name='notifications',
        on_delete=models.CASCADE,
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    channel = models.CharField(
        max_length=10,
        choices=Channel.choices,
        default=Channel.WEBSITE,
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    delivery_note = models.CharField(max_length=180, default='Saved on this website')
    email_sent = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Learning notification'
        verbose_name_plural = 'Learning notifications'

    def __str__(self):
        return f'{self.title} ({self.get_channel_display()})'
