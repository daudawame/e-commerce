from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Video, VideoCategory


@admin.register(VideoCategory)
class VideoCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'video_count')
    list_editable = ('order',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}

    @admin.display(description='Videos')
    def video_count(self, obj):
        return obj.videos.count()


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail_preview', 'title', 'category', 'duration',
        'featured', 'is_published', 'created_at',
    )
    list_editable = ('featured', 'is_published')
    list_filter = ('category', 'featured', 'is_published', 'created_at')
    search_fields = ('title', 'description', 'slug')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at', 'source_preview')
    date_hierarchy = 'created_at'
    list_per_page = 20
    fieldsets = (
        ('Video details', {
            'fields': ('title', 'slug', 'category', 'description'),
        }),
        ('Video source', {
            'fields': ('video_file', 'video_url', 'thumbnail', 'duration'),
            'description': 'Provide an uploaded video or a supported external link.',
        }),
        ('Publishing', {
            'fields': ('featured', 'is_published'),
        }),
        ('Preview and dates', {
            'fields': ('source_preview', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    actions = ('publish_videos', 'unpublish_videos')

    @admin.display(description='Cover')
    def thumbnail_preview(self, obj):
        if obj.thumbnail:
            return format_html(
                '<img src="{}" alt="" style="width:54px;height:36px;object-fit:cover;border-radius:6px;">',
                obj.thumbnail.url,
            )
        return '—'

    @admin.display(description='Source')
    def source_preview(self, obj):
        if obj.video_file:
            return format_html('<a href="{}" target="_blank" rel="noopener">Uploaded video</a>', obj.video_file.url)
        if obj.youtube_id:
            return format_html('<a href="{}" target="_blank" rel="noopener">YouTube video</a>', obj.video_url)
        if obj.video_url:
            return format_html('<a href="{}" target="_blank" rel="noopener">External video</a>', obj.video_url)
        return 'No video source yet.'

    @admin.action(description='Publish selected videos')
    def publish_videos(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} video(s) published.', level=messages.SUCCESS)

    @admin.action(description='Unpublish selected videos')
    def unpublish_videos(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} video(s) unpublished.', level=messages.SUCCESS)
