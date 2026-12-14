from django.contrib import admin, messages
from django.utils.html import format_html

from .models import GalleryCategory, GalleryImage


@admin.register(GalleryCategory)
class GalleryCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'order', 'photo_count')
    list_editable = ('order',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}

    @admin.display(description='Published photos')
    def photo_count(self, obj):
        return obj.published_count


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = (
        'photo_preview', 'title', 'category', 'is_published',
        'show_on_home', 'order', 'created_at',
    )
    list_editable = ('is_published', 'show_on_home', 'order')
    list_filter = ('category', 'is_published', 'show_on_home', 'created_at')
    search_fields = ('title', 'description', 'slug')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at', 'image_preview')
    date_hierarchy = 'created_at'
    list_per_page = 20
    fieldsets = (
        ('Photo details', {
            'fields': ('title', 'slug', 'category', 'description'),
        }),
        ('Image', {
            'fields': ('image', 'image_preview'),
            'description': 'Photos are displayed in the public gallery and lightbox.',
        }),
        ('Publishing', {
            'fields': ('is_published', 'show_on_home', 'order'),
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    actions = (
        'publish_photos', 'unpublish_photos',
        'add_to_homepage', 'remove_from_homepage',
    )

    @admin.display(description='Photo')
    def photo_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="" style="width:54px;height:36px;object-fit:cover;border-radius:6px;">',
                obj.image.url,
            )
        return '—'

    @admin.display(description='Current image')
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<a href="{}" target="_blank" rel="noopener">'
                '<img src="{}" alt="Current photo" style="max-width:320px;max-height:220px;border-radius:10px;">'
                '</a>',
                obj.image.url,
                obj.image.url,
            )
        return 'No image uploaded yet.'

    @admin.action(description='Publish selected photos')
    def publish_photos(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} photo(s) published.', level=messages.SUCCESS)

    @admin.action(description='Unpublish selected photos')
    def unpublish_photos(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} photo(s) unpublished.', level=messages.SUCCESS)

    @admin.action(description='Show selected photos on homepage')
    def add_to_homepage(self, request, queryset):
        updated = queryset.filter(is_published=True).update(show_on_home=True)
        self.message_user(
            request,
            f'{updated} published photo(s) added to the homepage.',
            level=messages.SUCCESS,
        )

    @admin.action(description='Remove selected photos from homepage')
    def remove_from_homepage(self, request, queryset):
        updated = queryset.update(show_on_home=False)
        self.message_user(
            request,
            f'{updated} photo(s) removed from the homepage.',
            level=messages.SUCCESS,
        )
