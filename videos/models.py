import os

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Case, IntegerField, Q, When
from django.templatetags.static import static
from django.urls import reverse
from django.utils.text import slugify

from victory.images import (
    build_pending_variants,
    optimise_image_field,
    responsive_srcset,
)

from .validators import (
    validate_thumbnail_file,
    validate_video_file,
    validate_video_url,
    youtube_video_id,
)


class VideoCategory(models.Model):
    """A topic used to group videos, such as Beekeeping Basics."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Video categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('videos:category', args=[self.slug])

    @property
    def published_count(self):
        return self.videos.filter(is_published=True).count()


class PublishedVideoManager(models.Manager):
    """Only videos safe to show to website visitors."""

    def get_queryset(self):
        return super().get_queryset().filter(is_published=True)


class Video(models.Model):
    """An educational or promotional video managed through Django admin."""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(
        VideoCategory,
        related_name='videos',
        on_delete=models.PROTECT,
    )
    video_file = models.FileField(
        upload_to='videos/',
        blank=True,
        null=True,
        validators=[validate_video_file],
        help_text='Upload an MP4, M4V, WEBM or MOV file (maximum 150 MB).',
    )
    video_url = models.URLField(
        blank=True,
        null=True,
        validators=[validate_video_url],
        help_text='A YouTube link or a direct HTTPS link to a video file.',
    )
    thumbnail = models.ImageField(
        upload_to='videos/thumbnails/',
        blank=True,
        null=True,
        validators=[validate_thumbnail_file],
        width_field='thumbnail_width',
        height_field='thumbnail_height',
        help_text='Optional cover image. A default image is used when empty.',
    )
    thumbnail_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    thumbnail_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    duration = models.CharField(
        max_length=20,
        blank=True,
        help_text='Optional running time, for example 8:24.',
    )
    featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    published = PublishedVideoManager()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_published', 'featured']),
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_thumbnail_name = (
            self.thumbnail.name if self.thumbnail and self.thumbnail._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'thumbnail')
        if not self.slug:
            base_slug = slugify(self.title) or 'video'
            slug = base_slug
            counter = 2
            while Video.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        build_pending_variants(self, 'thumbnail')

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if not self.video_file and not self.video_url:
            raise ValidationError({
                'video_file': 'Upload a video file or provide a video URL.',
            })

    def get_absolute_url(self):
        return reverse('videos:detail', args=[self.slug])

    @property
    def youtube_id(self):
        return youtube_video_id(self.video_url)

    @property
    def is_youtube(self):
        return bool(self.youtube_id)

    @property
    def youtube_embed_url(self):
        if not self.youtube_id:
            return ''
        return f'https://www.youtube-nocookie.com/embed/{self.youtube_id}?rel=0&modestbranding=1'

    @property
    def source_url(self):
        if self.video_file:
            return self.video_file.url
        if self.video_url and not self.is_youtube:
            return self.video_url
        return ''

    @property
    def video_mime_type(self):
        """Give the browser the correct hint for the chosen video source."""
        source = self.video_file.name if self.video_file else (self.video_url or '')
        extension = os.path.splitext(source.split('?', 1)[0])[1].lower()
        return {
            '.mp4': 'video/mp4',
            '.m4v': 'video/mp4',
            '.webm': 'video/webm',
            '.mov': 'video/quicktime',
        }.get(extension, 'video/mp4')

    @property
    def thumbnail_url(self):
        if self.thumbnail:
            return self.thumbnail.url
        return static('images/hero.jpg')

    @property
    def thumbnail_srcset(self):
        return responsive_srcset(self.thumbnail)

    @property
    def thumbnail_sizes(self):
        return '(max-width: 575px) 100vw, (max-width: 991px) 50vw, 33vw'

    @property
    def short_description(self):
        text = ' '.join(self.description.split())
        if len(text) <= 150:
            return text
        return text[:147].rsplit(' ', 1)[0] + '...'

    def related_videos(self, limit=4):
        """Published videos in the same category first, then any recent others."""
        return list(
            Video.published.exclude(pk=self.pk)
            .select_related('category')
            .annotate(
                same_category=Case(
                    When(Q(category=self.category), then=1),
                    default=0,
                    output_field=IntegerField(),
                ),
            )
            .order_by('-same_category', '-created_at')[:limit]
        )
