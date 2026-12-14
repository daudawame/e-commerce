from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import GalleryCategory, GalleryImage

PER_PAGE = 12


def _categories_with_counts():
    """All gallery categories, with their published photo counts."""
    return GalleryCategory.objects.annotate(
        photo_count=Count('images', filter=Q(images__is_published=True)),
    )


def _filtered_images(request, queryset=None):
    photos = queryset if queryset is not None else GalleryImage.published.all()
    photos = photos.select_related('category')

    query = request.GET.get('q', '').strip()
    if query:
        photos = photos.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    sort = request.GET.get('sort', 'newest')
    if sort == 'title':
        photos = photos.order_by('title')
    elif sort == 'order':
        photos = photos.order_by('order', '-created_at')
    else:
        photos = photos.order_by('-created_at')

    paginator = Paginator(photos, PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return {
        'page_obj': page_obj,
        'photos': page_obj.object_list,
        'query': query,
        'sort': sort,
        'querystring': params.urlencode(),
        'categories': _categories_with_counts(),
    }


def home(request):
    context = _filtered_images(request)
    context['page_title'] = 'Business activities & photo gallery'
    context['page_subtitle'] = 'A visual record of our beekeeping work, honey production and community activities.'
    return render(request, 'gallery/gallery.html', context)


def category(request, slug):
    category_obj = get_object_or_404(GalleryCategory, slug=slug)
    context = _filtered_images(
        request,
        GalleryImage.published.filter(category=category_obj),
    )
    context['page_title'] = category_obj.name
    context['page_subtitle'] = (
        category_obj.description or 'Published photos in this gallery category.'
    )
    context['active_category'] = category_obj
    return render(request, 'gallery/gallery.html', context)
