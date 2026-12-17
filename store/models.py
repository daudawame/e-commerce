import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


def _safe_static(path, fallback='/static/'):
    """Resolve a static URL without letting a missing manifest cause a 500."""
    try:
        return static(path)
    except Exception:
        clean = str(path).lstrip('/')
        return f'/static/{clean}' if clean else fallback

from victory.images import (
    build_pending_variants,
    optimise_image_field,
    responsive_srcset,
)

from .validators import validate_store_image


class Category(models.Model):
    """A shop category such as Natural Honey or Beekeeping Equipment."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(
        max_length=60,
        default='fa-solid fa-seedling',
        help_text='Font Awesome class, for example: fa-solid fa-jar',
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return f"{reverse('store:shop')}?category={self.slug}"


class Product(models.Model):
    """A honey product or item of beekeeping equipment."""

    category = models.ForeignKey(
        Category,
        related_name='products',
        on_delete=models.PROTECT,
    )
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    short_description = models.CharField(max_length=220)
    description = models.TextField()
    specifications = models.TextField(
        blank=True,
        help_text='One specification per line, for example: Material: Stainless steel',
    )
    price = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(
        max_length=60,
        blank=True,
        help_text='Pack size or unit, for example: 500 ml jar',
    )
    image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True,
        width_field='image_width',
        height_field='image_height',
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    stock = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', 'name']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = (
            self.image.name if self.image and self.image._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'image')
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 2
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        build_pending_variants(self, 'image')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('store:product_detail', args=[self.slug])

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static('images/product-placeholder.jpg')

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
    def in_stock(self):
        return self.stock > 0

    def active_promotion(self, at=None):
        """Return the currently valid promotion for this product, if any."""
        if hasattr(self, '_active_promotion'):
            return self._active_promotion
        at = at or timezone.now()
        return (
            Promotion.objects.filter(
                is_active=True,
                products=self,
                starts_at__lte=at,
                ends_at__gte=at,
            )
            .order_by('-ends_at', '-id')
            .first()
        )

    def effective_price(self, at=None):
        """Server-calculated selling price, never supplied by the browser."""
        if hasattr(self, '_effective_price'):
            return self._effective_price
        promotion = self.active_promotion(at)
        if promotion:
            return promotion.price_for(self, at=at)
        return self.price

    @property
    def current_price(self):
        return self.effective_price()

    @property
    def display_price(self):
        return self.effective_price()

    @property
    def on_offer(self):
        promotion = self.active_promotion()
        return bool(promotion and promotion.price_for(self) < self.price)

    @property
    def discount_percentage(self):
        if not self.on_offer:
            return 0
        saving = self.price - self.current_price
        return int((saving / self.price * 100).quantize(Decimal('1')))

    @property
    def specification_list(self):
        return [
            line.strip() for line in self.specifications.splitlines() if line.strip()
        ]


class DeliveryArea(models.Model):
    """An admin-managed delivery zone and its charge."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Delivery charge for this area. Use 0 for free delivery.',
    )
    estimated_days = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        help_text='Optional number of days used to calculate an estimated delivery date.',
    )
    instructions = models.TextField(
        blank=True,
        help_text='Delivery instructions shown to customers for this area.',
    )
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Promotion(models.Model):
    """A dated offer with a server-calculated selling price."""

    DISCOUNT_CHOICES = [
        ('percentage', 'Percentage off'),
        ('fixed', 'Fixed amount off'),
    ]

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.TextField(blank=True)
    banner = models.ImageField(
        upload_to='promotions/banners/',
        blank=True,
        null=True,
        validators=[validate_store_image],
        width_field='banner_width',
        height_field='banner_height',
    )
    banner_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    banner_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    banner_text = models.CharField(
        max_length=180,
        blank=True,
        help_text='Short message displayed over the banner.',
    )
    discount_type = models.CharField(
        max_length=20,
        choices=DISCOUNT_CHOICES,
        default='percentage',
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    featured = models.BooleanField(
        default=False,
        help_text='Give this offer extra prominence on the homepage.',
    )
    products = models.ManyToManyField(
        'Product',
        through='PromotionProduct',
        related_name='promotions',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-featured', '-starts_at', 'name']
        indexes = [
            models.Index(fields=['is_active', 'starts_at', 'ends_at']),
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_banner_name = (
            self.banner.name if self.banner and self.banner._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'banner')
        if not self.slug:
            base_slug = slugify(self.name) or 'offer'
            slug = base_slug
            counter = 2
            while Promotion.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        build_pending_variants(self, 'banner')

    def clean(self):
        super().clean()
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            from django.core.exceptions import ValidationError

            raise ValidationError({'ends_at': 'End date must be after the start date.'})

    def __str__(self):
        return self.name

    @property
    def banner_url(self):
        return self.banner.url if self.banner else ''

    @property
    def banner_srcset(self):
        return responsive_srcset(self.banner)

    def is_live(self, at=None):
        at = at or timezone.now()
        return (
            self.is_active
            and self.starts_at <= at <= self.ends_at
        )

    def price_for(self, product, link=None, at=None):
        """Return the final price for one product, calculated only on the server."""
        if not self.is_live(at):
            return product.price
        if link is None:
            link = PromotionProduct.objects.filter(promotion=self, product=product).first()
        if link and link.promotion_price is not None:
            return max(Decimal('0.00'), link.promotion_price)
        value = Decimal(self.discount_value or '0.00')
        if self.discount_type == 'percentage':
            price = Decimal(product.price) * (
                Decimal('1.00') - min(value, Decimal('100.00')) / Decimal('100.00')
            )
        else:
            price = Decimal(product.price) - value
        return max(Decimal('0.00'), price.quantize(Decimal('0.01')))

    def discount_for(self, product):
        return max(Decimal('0.00'), Decimal(product.price) - self.price_for(product))


class PromotionProduct(models.Model):
    """One product included in a promotion, with an optional exact price."""

    promotion = models.ForeignKey(
        Promotion,
        related_name='promotion_products',
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        related_name='promotion_links',
        on_delete=models.CASCADE,
    )
    promotion_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Optional exact promotional price. Leave blank to use the offer discount.',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['promotion', 'product'],
                name='unique_promotion_product',
            ),
        ]

    def __str__(self):
        return f'{self.promotion}: {self.product}'


class Order(models.Model):
    """A customer order placed through the website checkout."""

    STATUS_CHOICES = [
        ('pending', 'Order Received'),
        ('confirmed', 'Order Confirmed'),
        ('processing', 'Processing'),
        ('ready', 'Ready for Delivery'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    TRACKING_STEPS = [
        ('pending', 'Order Received'),
        ('confirmed', 'Order Confirmed'),
        ('processing', 'Processing'),
        ('ready', 'Ready for Delivery'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
    ]
    DELIVERY_STATUS_CHOICES = [
        ('pending', 'Awaiting confirmation'),
        ('preparing', 'Preparing for dispatch'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_CHOICES = [
        ('cod', 'Cash on delivery'),
        ('airtel', 'Airtel Money'),
        ('mpamba', 'TNM Mpamba'),
    ]
    DELIVERY_STATUS_BY_ORDER_STATUS = {
        'pending': 'pending',
        'confirmed': 'pending',
        'processing': 'preparing',
        'ready': 'preparing',
        'dispatched': 'dispatched',
        'delivered': 'delivered',
        'cancelled': 'cancelled',
    }

    reference = models.CharField(max_length=24, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='orders',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        help_text='Linked automatically when an authenticated customer checks out.',
    )
    full_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    location = models.CharField(max_length=220, help_text='Delivery location or address')
    delivery_area = models.ForeignKey(
        DeliveryArea,
        related_name='orders',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    delivery_address = models.TextField(
        blank=True,
        help_text='Full delivery address, including landmarks where useful.',
    )
    delivery_instructions = models.TextField(blank=True)
    delivery_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    estimated_delivery = models.DateTimeField(
        blank=True,
        null=True,
        help_text='Only shown to customers when an administrator has configured it.',
    )
    dispatch_reference = models.CharField(
        max_length=120,
        blank=True,
        help_text='Optional transport or dispatch reference.',
    )
    dispatched_at = models.DateTimeField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True)
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default='cod',
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivery_status = models.CharField(
        max_length=20,
        choices=DELIVERY_STATUS_CHOICES,
        default='pending',
    )
    status_updated_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['status', 'created_at']),
        ]

    def __str__(self):
        return f'{self.reference} — {self.full_name}'

    def save(self, *args, **kwargs):
        if not self.reference:
            stamp = timezone.localtime().strftime('%Y%m%d')
            self.reference = f'MAL-{stamp}-{uuid.uuid4().hex[:4].upper()}'
        old_status = None
        if self.pk:
            old_status = (
                Order.objects.filter(pk=self.pk)
                .values_list('status', flat=True)
                .first()
            )
        if old_status != self.status:
            self.status_updated_at = timezone.now()
            self.delivery_status = self.DELIVERY_STATUS_BY_ORDER_STATUS.get(
                self.status,
                self.delivery_status,
            )
            if self.status == 'dispatched' and not self.dispatched_at:
                self.dispatched_at = self.status_updated_at
            if self.status == 'delivered' and not self.delivered_at:
                self.delivered_at = self.status_updated_at
        super().save(*args, **kwargs)

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def status_label(self):
        return self.get_status_display()

    @property
    def delivery_status_label(self):
        return self.get_delivery_status_display()

    @property
    def tracking_steps(self):
        steps = []
        try:
            current_index = [
                step[0] for step in self.TRACKING_STEPS
            ].index(self.status)
        except ValueError:
            current_index = -1
        for index, (key, label) in enumerate(self.TRACKING_STEPS):
            steps.append({
                'key': key,
                'label': label,
                'complete': self.status != 'cancelled' and index <= current_index,
                'current': self.status != 'cancelled' and index == current_index,
            })
        return steps

    @property
    def can_track(self):
        return self.status != 'cancelled'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(
        Product,
        related_name='order_items',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    product_name = models.CharField(max_length=160)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f'{self.quantity} × {self.product_name}'

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class ContactMessage(models.Model):
    """A message submitted through any customer support form."""

    ENQUIRY_CHOICES = [
        ('general', 'General enquiry'),
        ('product', 'Product enquiry'),
        ('order', 'Order enquiry'),
        ('bulk', 'Bulk order enquiry'),
    ]
    STATUS_CHOICES = [
        ('new', 'New'),
        ('in_progress', 'In progress'),
        ('resolved', 'Resolved'),
    ]

    name = models.CharField(max_length=160)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    enquiry_type = models.CharField(
        max_length=20,
        choices=ENQUIRY_CHOICES,
        default='general',
    )
    subject = models.CharField(max_length=200)
    message = models.TextField()
    product = models.ForeignKey(
        Product,
        related_name='enquiries',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    order = models.ForeignKey(
        Order,
        related_name='enquiries',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    admin_response = models.TextField(blank=True)
    responded_at = models.DateTimeField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
        ]

    def __str__(self):
        return f'{self.subject} — {self.name}'

    @property
    def enquiry_type_label(self):
        return self.get_enquiry_type_display()


class Profile(models.Model):
    """Optional customer details for registered website users."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name='profile',
        on_delete=models.CASCADE,
    )
    phone = models.CharField(max_length=30, blank=True)
    default_delivery_area = models.ForeignKey(
        DeliveryArea,
        related_name='customer_profiles',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Profile for {self.user.get_username()}'


class Address(models.Model):
    """A saved delivery address belonging to a registered customer."""

    LABEL_CHOICES = [
        ('home', 'Home'),
        ('work', 'Work'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='addresses',
        on_delete=models.CASCADE,
    )
    label = models.CharField(max_length=20, choices=LABEL_CHOICES, default='home')
    recipient_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=30)
    delivery_area = models.ForeignKey(
        DeliveryArea,
        related_name='addresses',
        on_delete=models.PROTECT,
    )
    address_line = models.TextField(help_text='Street, village, landmark and town.')
    delivery_instructions = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_default', '-created_at']

    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user).exclude(pk=self.pk).update(
                is_default=False,
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_label_display()} — {self.recipient_name}'


class WishlistItem(models.Model):
    """A saved product for a registered customer."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='wishlist_items',
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        related_name='wishlist_items',
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_wishlist_product',
            ),
        ]

    def __str__(self):
        return f'{self.user.get_username()} — {self.product.name}'


class ApprovedReviewManager(models.Manager):
    """Reviews safe to show on public pages."""

    def get_queryset(self):
        return super().get_queryset().filter(is_approved=True)


class ProductReview(models.Model):
    """An administrator-approved review of a real purchased product."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='reviews',
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        related_name='reviews',
        on_delete=models.CASCADE,
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title = models.CharField(max_length=160, blank=True)
    body = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    approved = ApprovedReviewManager()

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_product_review',
            ),
        ]

    def __str__(self):
        return f'{self.product.name} — {self.rating}/5 by {self.user.get_username()}'


class ApprovedTestimonialManager(models.Manager):
    """Testimonials safe to show on public pages."""

    def get_queryset(self):
        return super().get_queryset().filter(is_approved=True)


class Testimonial(models.Model):
    """An administrator-managed testimonial from a real customer."""

    name = models.CharField(max_length=160)
    business = models.CharField(
        max_length=160,
        blank=True,
        help_text='Optional organisation or trading name.',
    )
    location = models.CharField(max_length=120, blank=True)
    message = models.TextField()
    photo = models.ImageField(
        upload_to='testimonials/',
        blank=True,
        null=True,
        validators=[validate_store_image],
        width_field='photo_width',
        height_field='photo_height',
    )
    photo_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    photo_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    is_approved = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    approved = ApprovedTestimonialManager()

    class Meta:
        ordering = ['-is_featured', '-created_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_photo_name = (
            self.photo.name if self.photo and self.photo._committed else ''
        )

    def save(self, *args, **kwargs):
        optimise_image_field(self, 'photo')
        super().save(*args, **kwargs)
        build_pending_variants(self, 'photo')

    def __str__(self):
        return self.name

    @property
    def photo_url(self):
        return self.photo.url if self.photo else ''


class NewsletterSubscriber(models.Model):
    """A visitor who opted in to business updates."""

    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(blank=True, null=True)
    source = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ['-subscribed_at']

    def __str__(self):
        return self.email


class NewsletterMessage(models.Model):
    """An administrator-prepared announcement, never sent automatically."""

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('ready', 'Ready'),
        ('published', 'Published on website'),
        ('archived', 'Archived'),
    ]

    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    summary = models.CharField(max_length=240, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='newsletter_messages',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    published_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'update'
            slug = base_slug
            counter = 2
            while NewsletterMessage.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        if self.status == 'published' and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('store:newsletter_detail', args=[self.slug])


class BulkEnquiry(models.Model):
    """A wholesale request saved for administrator follow-up."""

    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('quote_sent', 'Quote sent'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('converted', 'Converted to order'),
    ]

    business_name = models.CharField(max_length=180)
    contact_person = models.CharField(max_length=160)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    product = models.ForeignKey(
        Product,
        related_name='bulk_enquiries',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    product_requested = models.CharField(
        max_length=180,
        blank=True,
        help_text='Product name, including size or type where relevant. Optional if a product is selected.',
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )
    delivery_location = models.CharField(max_length=220)
    additional_information = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    agreed_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    admin_response = models.TextField(blank=True)
    responded_at = models.DateTimeField(blank=True, null=True)
    converted_order = models.ForeignKey(
        Order,
        related_name='bulk_enquiries',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
        ]

    def __str__(self):
        return f'{self.business_name} — {self.product_requested}'

    @property
    def status_label(self):
        return self.get_status_display()

    def mark_converted(self, order):
        self.converted_order = order
        self.status = 'converted'
        self.save(update_fields=['converted_order', 'status', 'updated_at'])


class CustomerNotification(models.Model):
    """A website notification belonging to a registered customer."""

    KIND_CHOICES = [
        ('order', 'Order update'),
        ('account', 'Account update'),
        ('update', 'Business update'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='notifications',
        on_delete=models.CASCADE,
    )
    order = models.ForeignKey(
        Order,
        related_name='notifications',
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='order')
    title = models.CharField(max_length=180)
    message = models.TextField()
    related_url = models.CharField(max_length=220, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]

    def __str__(self):
        return f'{self.title} — {self.user.get_username()}'

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])


class BusinessInfo(models.Model):
    """Administrator-managed public business details and policies."""

    business_name = models.CharField(
        max_length=180,
        default='Malandula Enterprise and General Supplies',
    )
    tagline = models.CharField(max_length=220, blank=True)
    about_text = models.TextField(blank=True)
    location = models.CharField(max_length=220, blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    whatsapp_number = models.CharField(
        max_length=40,
        blank=True,
        help_text='Digits only, including country code, for click-to-chat links.',
    )
    email = models.EmailField(blank=True)
    opening_hours = models.CharField(max_length=220, blank=True)
    delivery_policy = models.TextField(blank=True)
    returns_policy = models.TextField(blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    map_url = models.URLField(
        blank=True,
        help_text='Optional link to a map of the business location.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Business information'
        verbose_name_plural = 'Business information'

    def clean(self):
        super().clean()
        if self.pk is None and BusinessInfo.objects.exists():
            from django.core.exceptions import ValidationError

            raise ValidationError(
                'Business information already exists. Edit the existing record instead.'
            )

    def save(self, *args, **kwargs):
        if self.pk is None and BusinessInfo.objects.exists():
            existing = BusinessInfo.objects.first()
            self.pk = existing.pk
        super().save(*args, **kwargs)

    def __str__(self):
        return self.business_name

    @property
    def whatsapp_url(self):
        if not self.whatsapp_number:
            return 'https://wa.me/265999324743'
        digits = ''.join(character for character in self.whatsapp_number if character.isdigit())
        return f'https://wa.me/{digits}' if digits else 'https://wa.me/265999324743'
