from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from videos.models import Video

from .forms import BookingLookupForm, TrainingBookingForm, initial_status
from .models import (
    BOOKING_ACTIVE_STATUSES,
    SESSION_OPEN_STATUSES,
    Article,
    ArticleCategory,
    ArticleFormat,
    FAQ,
    LearningSettings,
    SessionStatus,
    TrainingBooking,
    TrainingProgramme,
    TrainingSession,
    find_recent_duplicate,
    normalize_phone,
)

PER_PAGE = 9


def _categories_with_articles():
    """All learning categories, with their published article counts."""
    return ArticleCategory.objects.annotate(
        article_count=Count('articles', filter=Q(articles__is_published=True)),
    )


def _filtered_articles(request, queryset=None):
    articles = queryset if queryset is not None else Article.published.all()
    articles = articles.select_related('category')

    query = request.GET.get('q', '').strip()
    if query:
        articles = articles.filter(
            Q(title__icontains=query)
            | Q(summary__icontains=query)
            | Q(body__icontains=query)
            | Q(category__name__icontains=query)
        )

    sort = request.GET.get('sort', 'newest')
    if sort == 'title':
        articles = articles.order_by('title')
    else:
        articles = articles.order_by('-created_at')

    paginator = Paginator(articles, PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return {
        'page_obj': page_obj,
        'articles': page_obj.object_list,
        'query': query,
        'sort': sort,
        'querystring': params.urlencode(),
        'categories': _categories_with_articles(),
    }


def home(request):
    article_stats = Article.published.aggregate(
        total=Count('pk'),
        tutorials=Count('pk', filter=Q(format=ArticleFormat.TUTORIAL)),
    )
    published_faqs = FAQ.objects.filter(is_published=True)
    today = timezone.localdate()
    upcoming_sessions = (
        TrainingSession.objects.filter(
            date__gte=today,
            status__in=SESSION_OPEN_STATUSES,
            programme__is_published=True,
            programme__is_available=True,
        )
        .select_related('programme')
        .order_by('date', 'start_time')[:4]
    )
    return render(request, 'learning/home.html', {
        'categories': _categories_with_articles(),
        'featured_articles': Article.published.filter(
            featured=True,
        ).select_related('category')[:3],
        'latest_articles': Article.published.select_related('category').order_by('-created_at')[:6],
        'tutorials': Article.published.filter(
            format=ArticleFormat.TUTORIAL,
        ).select_related('category').order_by('-created_at')[:3],
        'learning_videos': Video.published.select_related('category').order_by('-created_at')[:3],
        'faqs': published_faqs.select_related('category').order_by('order')[:5],
        'programmes': TrainingProgramme.available.select_related('category')[:3],
        'upcoming_sessions': upcoming_sessions,
        'total_articles': article_stats['total'],
        'total_tutorials': article_stats['tutorials'],
        'total_videos': Video.published.count(),
        'total_categories': ArticleCategory.objects.count(),
        'total_faqs': published_faqs.count(),
        'total_programmes': TrainingProgramme.available.count(),
    })


def articles(request):
    context = _filtered_articles(request)
    context['page_title'] = 'Beekeeping articles'
    context['page_subtitle'] = 'Practical information prepared by Malandula Enterprise.'
    return render(request, 'learning/articles.html', context)


def materials(request):
    """Published learning materials: PDFs, notes, guides and articles."""
    context = _filtered_articles(
        request,
        Article.published.exclude(format=ArticleFormat.TUTORIAL),
    )
    context['page_title'] = 'Learning Materials'
    context['page_subtitle'] = (
        'Read guides, notes and articles online or download approved PDF resources.'
    )
    context['active_materials'] = True
    return render(request, 'learning/articles.html', context)


def tutorials(request):
    context = _filtered_articles(
        request,
        Article.published.filter(format=ArticleFormat.TUTORIAL),
    )
    context['page_title'] = 'Step-by-step tutorials'
    context['page_subtitle'] = 'Follow each tutorial one step at a time.'
    context['active_format'] = ArticleFormat.TUTORIAL
    return render(request, 'learning/articles.html', context)


def category(request, slug):
    category_obj = get_object_or_404(ArticleCategory, slug=slug)
    context = _filtered_articles(
        request,
        Article.published.filter(category=category_obj),
    )
    context['page_title'] = category_obj.name
    context['page_subtitle'] = category_obj.description or 'Articles, tutorials and guides in this topic.'
    context['active_category'] = category_obj
    return render(request, 'learning/articles.html', context)


def article_detail(request, slug):
    article_obj = get_object_or_404(
        Article.published.select_related('category', 'video'),
        slug=slug,
    )

    related = list(
        Article.published.exclude(pk=article_obj.pk)
        .filter(category=article_obj.category)
        .select_related('category')[:3]
    )
    if len(related) < 3:
        used_ids = [item.pk for item in related]
        extras = (
            Article.published.exclude(pk=article_obj.pk)
            .exclude(pk__in=used_ids)
            .select_related('category')[:3 - len(related)]
        )
        related.extend(extras)

    image_path = article_obj.image_url or static('images/hero.jpg')
    article_schema = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        'headline': article_obj.title,
        'description': article_obj.short_summary,
        'image': request.build_absolute_uri(image_path),
        'mainEntityOfPage': request.build_absolute_uri(article_obj.get_absolute_url()),
        'datePublished': article_obj.display_published_at.isoformat(),
        'dateModified': article_obj.updated_at.isoformat(),
        'author': {
            '@type': 'Organization',
            'name': article_obj.author_name,
        },
        'publisher': {
            '@type': 'Organization',
            'name': 'Malandula Enterprise and General Supplies',
        },
    }

    return render(request, 'learning/article_detail.html', {
        'article': article_obj,
        'steps': article_obj.steps.all(),
        'photos': article_obj.photos.all(),
        'supporting_videos': article_obj.public_videos(),
        'related_articles': related,
        'og_image_url': request.build_absolute_uri(image_path),
        'article_schema': article_schema,
    })


def programmes(request):
    """Published training programmes visitors can book into."""
    queryset = TrainingProgramme.available.select_related('category')
    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )
    queryset = queryset.annotate(
        session_count=Count(
            'sessions',
            filter=Q(
                sessions__date__gte=timezone.localdate(),
                sessions__status__in=SESSION_OPEN_STATUSES,
            ),
        ),
    ).order_by('-featured', 'name')
    paginator = Paginator(queryset, PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'learning/programmes.html', {
        'page_obj': page_obj,
        'programmes': page_obj.object_list,
        'query': query,
    })


def programme_detail(request, slug):
    programme_obj = get_object_or_404(
        TrainingProgramme.available.select_related('category'),
        slug=slug,
    )
    sessions = list(programme_obj.upcoming_sessions())
    related_materials = Article.published.filter(
        category=programme_obj.category,
    ).select_related('category')[:3]
    return render(request, 'learning/programme_detail.html', {
        'programme': programme_obj,
        'sessions': sessions,
        'related_materials': related_materials,
    })


def sessions(request):
    """All sessions currently open for booking."""
    queryset = TrainingSession.objects.filter(
        date__gte=timezone.localdate(),
        status__in=SESSION_OPEN_STATUSES,
        programme__is_published=True,
        programme__is_available=True,
    ).select_related('programme').order_by('date', 'start_time')

    programme_slug = request.GET.get('programme', '').strip()
    active_programme = None
    if programme_slug:
        active_programme = TrainingProgramme.available.filter(slug=programme_slug).first()
        if active_programme:
            queryset = queryset.filter(programme=active_programme)
    return render(request, 'learning/sessions.html', {
        'sessions': queryset,
        'programmes': TrainingProgramme.available.all(),
        'active_programme': active_programme,
    })


def book(request):
    """Book a training session without creating an account."""
    programme_slug = request.GET.get('programme', '')
    session_pk = request.GET.get('session', '')
    selected_programme = None
    selected_session = None
    if programme_slug:
        selected_programme = TrainingProgramme.available.filter(slug=programme_slug).first()
    if session_pk:
        selected_session = TrainingSession.objects.filter(pk=session_pk).first()

    if request.method == 'POST':
        form = TrainingBookingForm(request.POST)
        if form.is_valid():
            session = form.cleaned_data['session']
            participants = form.cleaned_data['participants']
            try:
                with transaction.atomic():
                    # Lock the session row for the duration of this transaction.
                    # On SQLite this serialises writers; on other backends
                    # select_for_update prevents two customers taking the last
                    # seats at the same instant.
                    locked_session = TrainingSession.objects.select_for_update().get(
                        pk=session.pk
                    )
                    if not locked_session.is_bookable:
                        form.add_error(
                            'session',
                            'This session is closed or fully booked. Please choose another.',
                        )
                    elif find_recent_duplicate(
                        locked_session, form.cleaned_data['phone']
                    ):
                        form.add_error(
                            'phone',
                            'A booking for this session was just submitted with this number.',
                        )
                    elif participants > locked_session.available_seats:
                        form.add_error(
                            'participants',
                            'Only a few places remain. Please choose fewer participants or another session.',
                        )
                    else:
                        booking = form.save(commit=False)
                        booking.session = locked_session
                        booking.status = initial_status()
                        booking.save()
                        locked_session.sync_capacity_status()
                        request.session['last_learning_booking'] = booking.reference
                        messages.success(
                            request,
                            'Your booking has been saved. Use the reference below to check its status.',
                        )
                        return redirect(
                            reverse(
                                'learning:booking_confirmation',
                                args=[booking.reference],
                            )
                        )
            except TrainingSession.DoesNotExist:
                form.add_error('session', 'That session is no longer available.')
    else:
        form = TrainingBookingForm(programme=selected_programme)
        if selected_session:
            form.initial.update({
                'programme': selected_session.programme_id,
                'session': selected_session.pk,
                'preferred_date': selected_session.date,
                'preferred_time': selected_session.start_time,
                'training_type': selected_session.programme.training_type,
                'location': selected_session.location,
            })

    bookable_sessions = [
        {
            'id': session.pk,
            'programme': session.programme_id,
            'programme_name': session.programme.name,
            'title': session.title,
            'date': session.date.isoformat(),
            'start_time': session.start_time.strftime('%H:%M'),
            'end_time': session.end_time.strftime('%H:%M'),
            'location': session.location,
            'training_type': session.programme.training_type,
            'seats': session.available_seats,
            'label': (
                f'{session.title} — {session.date:%d %b %Y}, '
                f'{session.start_time:%H:%M} ({session.available_seats} places left)'
            ),
        }
        for session in (
            TrainingSession.objects.filter(
                status=SessionStatus.SCHEDULED,
                date__gte=timezone.localdate(),
                programme__is_published=True,
                programme__is_available=True,
            )
            .select_related('programme')
            .order_by('date', 'start_time')
        )
        if session.is_bookable
    ]
    return render(request, 'learning/booking_form.html', {
        'form': form,
        'settings': LearningSettings.current(),
        'selected_programme': selected_programme,
        'selected_session': selected_session,
        'bookable_sessions': bookable_sessions,
    })


def booking_confirmation(request, reference):
    booking = TrainingBooking.objects.filter(
        reference=reference,
    ).select_related('session__programme').first()
    authorised = bool(
        booking and request.session.get('last_learning_booking') == booking.reference
    )
    if not booking or not authorised:
        messages.info(
            request,
            'Enter your booking reference and phone number to see your booking.',
        )
        return redirect('learning:booking_status')
    return render(request, 'learning/booking_confirmation.html', {
        'booking': booking,
        'settings': LearningSettings.current(),
    })


def booking_status(request):
    """Look up one booking by reference plus the phone number used to book."""
    form = BookingLookupForm(request.POST or None)
    booking = None
    errors = []
    if request.method == 'POST' and form.is_valid():
        booking = TrainingBooking.objects.filter(
            reference=form.cleaned_data['reference'],
            phone=normalize_phone(form.cleaned_data['phone']),
        ).select_related('session__programme').first()
        if booking:
            request.session['last_learning_booking'] = booking.reference
            errors = []
        else:
            errors = [
                'No booking matched that reference and phone number. '
                'Check both details or contact us for help.'
            ]
    return render(request, 'learning/booking_status.html', {
        'form': form,
        'booking': booking,
        'errors': errors,
        'settings': LearningSettings.current(),
    })


def faq(request):
    published_faqs = list(
        FAQ.objects.filter(is_published=True)
        .select_related('category')
        .order_by('order')
    )

    grouped = []
    for category_obj in ArticleCategory.objects.all():
        items = [item for item in published_faqs if item.category_id == category_obj.pk]
        if items:
            grouped.append({'category': category_obj, 'faqs': items})

    ungrouped = [item for item in published_faqs if item.category_id is None]
    if ungrouped:
        grouped.append({'category': None, 'faqs': ungrouped})

    faq_schema = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [
            {
                '@type': 'Question',
                'name': item.question,
                'acceptedAnswer': {'@type': 'Answer', 'text': item.answer},
            }
            for item in published_faqs
        ],
    }

    return render(request, 'learning/faq.html', {
        'faq_groups': grouped,
        'total_faqs': len(published_faqs),
        'faq_schema': faq_schema,
    })
