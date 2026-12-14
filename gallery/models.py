from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from victory.images import (
    build_pending_variants,
    optimise_image_field,
    responsive_srcset,
)

from .validators import validate_gallery_image


class GalleryCategory(models.Model):
    """An administrator-managed topic for business activity photos."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, default='fa-solid fa-images')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Gallery category'
        verbose_name_plural = 'Gallery categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('gallery:category', args=[self.slug])

    @property
    def published_count(self):
        return self.images.filter(is_published=True).count()


class PublishedGalleryImageManager(models.Manager):
    """Only photos safe to show to website visitors."""

    def get_queryset(self):
        return super().get_queryset().filter(is_published=True)


class GalleryImage(models.Model):
    """A photo of a Malandula Enterprise activity, with admin-written details."""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.ForeignKey(
        GalleryCategory,
        related_name='images',
        on_delete=models.PROTECT,
    )
    image = models.ImageField(
        upload_to='gallery/photos/',
        validators=[validate_gallery_image],
        width_field='image_width',
        height_field='image_height',
        help_text='Upload a JPG, PNG, WEBP or GIF image (maximum 10 MB).',
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    show_on_home = models.BooleanField(
        default=False,
        help_text='Show this photo in the gallery section of the homepage.',
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    published = PublishedGalleryImageManager()

    class Meta:
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(fields=['is_published', 'show_on_home']),
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = (
            self.image.name if self.image and self.image._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'image')
        if not self.slug:
            base_slug = slugify(self.title) or 'photo'
            slug = base_slug
            counter = 2
            while GalleryImage.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        build_pending_variants(self, 'image')

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return f'{reverse("gallery:home")}#photo-{self.pk}'

    @property
    def image_url(self):
        return self.image.url if self.image else ''

    @property
    def image_srcset(self):
        return responsive_srcset(self.image)

    @property
    def image_sizes(self):
        return (
            '(max-width: 575px) 100vw, '
            '(max-width: 991px) 50vw, '
            '(max-width: 1399px) 33vw, 25vw'
        )

    @property
    def short_description(self):
        text = ' '.join((self.description or self.title).split())
        if len(text) <= 140:
            return text
        return text[:137].rsplit(' ', 1)[0] + '...'
