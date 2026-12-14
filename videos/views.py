from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import Video, VideoCategory

PER_PAGE = 9


def _categories_with_videos():
    """Categories that have at least one published video."""
    return VideoCategory.objects.annotate(
        video_count=Count('videos', filter=Q(videos__is_published=True)),
    ).filter(video_count__gt=0)


def _filtered_videos(request, queryset=None):
    videos = queryset if queryset is not None else Video.published.all()
    videos = videos.select_related('category')

    query = request.GET.get('q', '').strip()
    if query:
        videos = videos.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    sort = request.GET.get('sort', 'newest')
    if sort == 'title':
        videos = videos.order_by('title')
    elif sort == 'featured':
        videos = videos.order_by('-featured', '-created_at')
    else:
        videos = videos.order_by('-created_at')

    paginator = Paginator(videos, PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return {
        'page_obj': page_obj,
        'videos': page_obj.object_list,
        'query': query,
        'sort': sort,
        'querystring': params.urlencode(),
        'categories': _categories_with_videos(),
    }


def home(request):
    context = _filtered_videos(request)
    # Keep search results focused: featured videos would otherwise re-show
    # titles that do not match the visitor's query.
    context['featured_videos'] = (
        Video.published.filter(featured=True).select_related('category')[:3]
        if not context['query']
        else Video.published.none()
    )
    context['total_videos'] = Video.published.count()
    return render(request, 'videos/home.html', context)


def categories(request):
    return render(request, 'videos/categories.html', {
        'categories': _categories_with_videos(),
        'total_videos': Video.published.count(),
    })


def category(request, slug):
    category_obj = get_object_or_404(VideoCategory, slug=slug)
    context = _filtered_videos(
        request,
        Video.published.filter(category=category_obj),
    )
    context['active_category'] = category_obj
    context['total_videos'] = Video.published.filter(category=category_obj).count()
    return render(request, 'videos/category.html', context)


def _schema_duration(value):
    """Convert the admin's simple M:SS or H:MM:SS text to ISO 8601."""
    parts = (value or '').split(':')
    if len(parts) not in (2, 3) or not all(part.isdigit() for part in parts):
        return ''
    numbers = [int(part) for part in parts]
    if len(numbers) == 2:
        minutes, seconds = numbers
        return f'PT{minutes}M{seconds}S'
    hours, minutes, seconds = numbers
    return f'PT{hours}H{minutes}M{seconds}S'


def detail(request, slug):
    video = get_object_or_404(
        Video.published.select_related('category'),
        slug=slug,
    )

    video_url = request.build_absolute_uri(video.get_absolute_url())
    image_url = request.build_absolute_uri(video.thumbnail_url)
    schema = {
        '@context': 'https://schema.org',
        '@type': 'VideoObject',
        'name': video.title,
        'description': video.description,
        'thumbnailUrl': image_url,
        'uploadDate': video.created_at.isoformat(),
        'url': video_url,
    }
    duration = _schema_duration(video.duration)
    if duration:
        schema['duration'] = duration
    if video.source_url:
        schema['contentUrl'] = request.build_absolute_uri(video.source_url)
    if video.is_youtube:
        schema['embedUrl'] = video.youtube_embed_url

    return render(request, 'videos/detail.html', {
        'video': video,
        'related_videos': video.related_videos(4),
        'og_image_url': image_url,
        'video_schema': schema,
    })
