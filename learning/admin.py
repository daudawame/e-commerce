from django.contrib import admin, messages
from django.utils.html import format_html

from .models import (
    Article,
    ArticleCategory,
    BookingStatus,
    FAQ,
    LearningMaterial,
    LearningSettings,
    SessionStatus,
    TrainingBooking,
    TrainingNotification,
    TrainingProgramme,
    TrainingSession,
    Tutorial,
    TutorialPhoto,
    TutorialStep,
)


class TutorialStepInline(admin.TabularInline):
    model = TutorialStep
    extra = 1
    fields = ('order', 'title', 'body')


class TutorialPhotoInline(admin.TabularInline):
    model = TutorialPhoto
    extra = 1
    fields = ('order', 'image', 'caption', 'image_preview')
    readonly_fields = ('image_preview',)

    @admin.display(description='Preview')
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" alt="" width="80" height="53" loading="lazy" '
                'style="object-fit:cover;border-radius:6px;">',
                obj.image.url,
            )
        return '—'


@admin.register(ArticleCategory)
class ArticleCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'order', 'article_count')
    list_editable = ('order',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}

    @admin.display(description='Published articles')
    def article_count(self, obj):
        return obj.published_count


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = (
        'cover_preview', 'title', 'category', 'format', 'featured',
        'is_published', 'order', 'created_at',
    )
    list_editable = ('featured', 'is_published', 'order')
    list_filter = ('category', 'format', 'featured', 'is_published', 'created_at')
    search_fields = ('title', 'summary', 'body', 'slug', 'author')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at', 'attachment_preview')
    date_hierarchy = 'created_at'
    list_per_page = 20
    inlines = (TutorialStepInline,)
    fieldsets = (
        ('Article details', {
            'fields': (
                'title', 'slug', 'category', 'format', 'summary', 'body',
                'author', 'published_at', 'duration', 'difficulty',
            ),
        }),
        ('Media', {
            'fields': (
                'image', 'document', 'video', 'videos', 'attachment_preview',
            ),
            'description': (
                'Attach an image, downloadable PDF and/or videos managed in the '
                'Videos app. Only published videos appear on the live page.'
            ),
        }),
        ('Publishing', {
            'fields': ('featured', 'is_published', 'order'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    actions = ('publish_articles', 'unpublish_articles')

    @admin.display(description='Cover')
    def cover_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" style="width:54px;height:36px;object-fit:cover;border-radius:6px;" loading="lazy">',
                obj.image.url,
            )
        return '—'

    @admin.display(description='Attachments')
    def attachment_preview(self, obj):
        parts = []
        if obj.image:
            parts.append(format_html('<a href="{}" target="_blank" rel="noopener">View image</a>', obj.image.url))
        if obj.document:
            parts.append(format_html('<a href="{}" target="_blank" rel="noopener">Download resource</a>', obj.document.url))
        if obj.video:
            parts.append(format_html('<a href="{}" target="_blank" rel="noopener">View attached video: {}</a>', obj.video.get_absolute_url(), obj.video.title))
        if not parts:
            return 'No image, document or video attached yet.'
        return format_html('<br>'.join(['{}'] * len(parts)), *parts)

    @admin.action(description='Publish selected articles')
    def publish_articles(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} article(s) published.', level=messages.SUCCESS)

    @admin.action(description='Unpublish selected articles')
    def unpublish_articles(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} article(s) unpublished.', level=messages.SUCCESS)


@admin.register(LearningMaterial)
class LearningMaterialAdmin(ArticleAdmin):
    """Dedicated screen for PDFs, notes, guides and articles."""

    inlines = ()
    fieldsets = (
        ('Learning material', {
            'fields': (
                'title', 'slug', 'category', 'format', 'summary', 'body',
                'author', 'published_at', 'duration', 'difficulty',
            ),
        }),
        ('Files and videos', {
            'fields': ('image', 'document', 'video', 'videos', 'attachment_preview'),
        }),
        ('Publishing', {
            'fields': ('featured', 'is_published', 'order'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault('format', 'article')
        return initial

    def save_model(self, request, obj, form, change):
        if not change and obj.format == 'tutorial':
            obj.format = 'article'
        super().save_model(request, obj, form, change)


@admin.register(Tutorial)
class TutorialAdmin(ArticleAdmin):
    """Dedicated screen for step-by-step tutorials with photos and videos."""

    inlines = (TutorialStepInline, TutorialPhotoInline)
    fieldsets = (
        ('Tutorial', {
            'fields': (
                'title', 'slug', 'category', 'summary', 'body',
                'author', 'published_at', 'duration', 'difficulty',
            ),
        }),
        ('Images and videos', {
            'fields': ('image', 'video', 'videos', 'attachment_preview'),
            'description': 'Add steps and supporting photographs below.',
        }),
        ('Publishing', {
            'fields': ('featured', 'is_published', 'order'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    list_filter = ('category', 'difficulty', 'featured', 'is_published')

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial['format'] = 'tutorial'
        return initial

    def save_model(self, request, obj, form, change):
        obj.format = 'tutorial'
        super().save_model(request, obj, form, change)


@admin.register(TutorialPhoto)
class TutorialPhotoAdmin(admin.ModelAdmin):
    list_display = ('image_preview', 'article', 'caption', 'order')
    list_editable = ('order',)
    search_fields = ('caption', 'article__title')
    readonly_fields = ('image_preview',)

    @admin.display(description='Preview')
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" alt="" width="80" height="53" loading="lazy" '
                'style="object-fit:cover;border-radius:6px;">',
                obj.image.url,
            )
        return '—'


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'order', 'is_published', 'updated_at')
    list_editable = ('order', 'is_published')
    list_filter = ('category', 'is_published')
    search_fields = ('question', 'answer')


@admin.register(TrainingProgramme)
class TrainingProgrammeAdmin(admin.ModelAdmin):
    list_display = (
        'programme_image', 'name', 'category', 'training_type',
        'duration', 'is_available', 'is_published', 'featured',
    )
    list_editable = ('is_available', 'is_published', 'featured')
    list_filter = ('category', 'training_type', 'is_available', 'is_published', 'featured')
    search_fields = ('name', 'description', 'learning_objectives')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at', 'image_preview')
    list_per_page = 20
    fieldsets = (
        ('Programme', {
            'fields': (
                'name', 'slug', 'category', 'description', 'training_type',
                'duration', 'location', 'learning_objectives', 'requirements',
            ),
        }),
        ('Image', {
            'fields': ('image', 'image_preview'),
            'description': 'Use a clear photograph around 900 × 600 pixels. Large uploads are resized automatically.',
        }),
        ('Availability', {
            'fields': ('featured', 'is_available', 'is_published'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    actions = ('publish_programmes', 'close_programmes')

    @admin.display(description='Image')
    def programme_image(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" width="72" height="48" loading="lazy" '
                'style="object-fit:cover;border-radius:6px;">',
                obj.image.url,
            )
        return '—'

    @admin.display(description='Preview')
    def image_preview(self, obj):
        return self.programme_image(obj)

    @admin.action(description='Publish selected programmes')
    def publish_programmes(self, request, queryset):
        count = queryset.update(is_published=True, is_available=True)
        self.message_user(request, f'{count} programme(s) published.', level=messages.SUCCESS)

    @admin.action(description='Close selected programmes to bookings')
    def close_programmes(self, request, queryset):
        count = queryset.update(is_available=False)
        self.message_user(request, f'{count} programme(s) closed.', level=messages.SUCCESS)


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'programme', 'date', 'start_time', 'end_time',
        'location', 'available_seats', 'max_participants', 'status',
    )
    list_editable = ('status',)
    list_filter = ('status', 'date', 'programme')
    search_fields = ('title', 'location', 'programme__name')
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at', 'seats_summary')
    list_per_page = 20
    fieldsets = (
        ('Session', {
            'fields': (
                'programme', 'title', 'date', 'start_time', 'end_time',
                'location', 'additional_instructions',
            ),
        }),
        ('Capacity and deadline', {
            'fields': (
                'max_participants', 'seats_summary', 'booking_deadline', 'status',
            ),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    actions = ('complete_sessions', 'cancel_sessions', 'reopen_sessions')

    @admin.display(description='Seats')
    def seats_summary(self, obj):
        if not obj or not obj.pk:
            return 'Save the session first to see live seat counts.'
        return f'{obj.available_seats} available of {obj.max_participants} ({obj.seats_taken} booked)'

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.sync_capacity_status()

    @admin.action(description='Mark sessions as completed')
    def complete_sessions(self, request, queryset):
        for session in queryset.exclude(status=SessionStatus.COMPLETED):
            session.status = SessionStatus.COMPLETED
            session.save()
        self.message_user(request, 'Selected sessions marked as completed.', level=messages.SUCCESS)

    @admin.action(description='Cancel selected sessions')
    def cancel_sessions(self, request, queryset):
        for session in queryset.exclude(status=SessionStatus.CANCELLED):
            session.status = SessionStatus.CANCELLED
            session.save()
        self.message_user(request, 'Selected sessions cancelled. Website notices were saved for participants.', level=messages.SUCCESS)

    @admin.action(description='Reopen selected sessions')
    def reopen_sessions(self, request, queryset):
        for session in queryset.exclude(status=SessionStatus.SCHEDULED):
            session.status = SessionStatus.SCHEDULED
            session.save()
        self.message_user(request, 'Selected sessions reopened.', level=messages.SUCCESS)


@admin.register(TrainingBooking)
class TrainingBookingAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'full_name', 'phone', 'programme_name', 'session_date',
        'participants', 'status', 'created_at',
    )
    list_editable = ('status',)
    list_filter = ('status', 'training_type', 'created_at', 'session__date')
    search_fields = (
        'reference', 'full_name', 'phone', 'email',
        'session__programme__name', 'session__title',
    )
    date_hierarchy = 'created_at'
    readonly_fields = (
        'reference', 'created_at', 'updated_at', 'notification_summary',
    )
    list_per_page = 25
    actions = (
        'approve_bookings', 'reject_bookings', 'cancel_bookings',
        'confirm_attendance',
    )
    fieldsets = (
        ('Booking', {
            'fields': (
                'reference', 'session', 'full_name', 'phone', 'email',
                'participants', 'training_type', 'location',
                'preferred_date', 'preferred_time', 'additional_information',
            ),
        }),
        ('Management', {
            'fields': ('status', 'admin_notes', 'notification_summary'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    @admin.display(description='Programme', ordering='session__programme__name')
    def programme_name(self, obj):
        return obj.session.programme.name

    @admin.display(description='Session date', ordering='session__date')
    def session_date(self, obj):
        return obj.session.date

    @admin.display(description='Notifications')
    def notification_summary(self, obj):
        if not obj or not obj.pk:
            return 'Saved after the booking is created.'
        notices = list(obj.notifications.all()[:5])
        if not notices:
            return 'No notices yet.'
        parts = [
            format_html('<strong>{}</strong>: {}', notice.title, notice.delivery_note)
            for notice in notices
        ]
        return format_html('<br>'.join(['{}'] * len(parts)), *parts)

    def _set_status(self, request, queryset, status, label):
        count = 0
        for booking in queryset.exclude(status=status):
            booking.status = status
            booking.save(update_fields=['status', 'updated_at'])
            count += 1
        self.message_user(request, f'{count} booking(s) {label}.', level=messages.SUCCESS)

    @admin.action(description='Approve selected bookings')
    def approve_bookings(self, request, queryset):
        self._set_status(request, queryset, BookingStatus.CONFIRMED, 'approved')

    @admin.action(description='Reject selected bookings')
    def reject_bookings(self, request, queryset):
        self._set_status(request, queryset, BookingStatus.REJECTED, 'rejected')

    @admin.action(description='Cancel selected bookings')
    def cancel_bookings(self, request, queryset):
        self._set_status(request, queryset, BookingStatus.CANCELLED, 'cancelled')

    @admin.action(description='Confirm attendance')
    def confirm_attendance(self, request, queryset):
        self._set_status(request, queryset, BookingStatus.ATTENDED, 'marked as attended')


@admin.register(LearningSettings)
class LearningSettingsAdmin(admin.ModelAdmin):
    list_display = ('require_booking_approval', 'email_notifications_enabled', 'updated_at')
    fieldsets = (
        ('Bookings', {
            'fields': ('require_booking_approval', 'contact_note'),
        }),
        ('Notifications', {
            'fields': (
                'email_notifications_enabled',
                'send_approaching_session_notices',
                'approaching_days',
            ),
            'description': (
                'Website notices are always saved. Email notices are attempted '
                'only when a real email backend is configured and enabled here.'
            ),
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TrainingNotification)
class TrainingNotificationAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'booking', 'kind', 'channel', 'delivery_note',
        'email_sent', 'is_read', 'created_at',
    )
    list_filter = ('kind', 'channel', 'email_sent', 'is_read')
    search_fields = ('title', 'message', 'booking__reference', 'booking__full_name')
    readonly_fields = (
        'booking', 'kind', 'channel', 'title', 'message',
        'delivery_note', 'email_sent', 'created_at',
    )
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False
