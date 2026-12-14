"""Live learning figures and links for the custom Malandula admin dashboard."""

from collections import OrderedDict

from django.db.models import Count, Sum
from django.urls import reverse
from django.utils import timezone

from .models import (
    BOOKING_ACTIVE_STATUSES,
    SESSION_OPEN_STATUSES,
    Article,
    BookingStatus,
    FAQ,
    LearningSettings,
    SessionStatus,
    TrainingBooking,
    TrainingProgramme,
    TrainingSession,
    Video,
)


def learning_dashboard_links():
    return {
        'learning_overview': reverse('admin-learning-overview'),
        'learning_materials': reverse('admin:learning_learningmaterial_changelist'),
        'learning_materials_add': reverse('admin:learning_learningmaterial_add'),
        'tutorials': reverse('admin:learning_tutorial_changelist'),
        'tutorials_add': reverse('admin:learning_tutorial_add'),
        'video_tutorials': reverse('admin:videos_video_changelist'),
        'programmes': reverse('admin:learning_trainingprogramme_changelist'),
        'sessions': reverse('admin:learning_trainingsession_changelist'),
        'bookings': reverse('admin-learning-bookings'),
        'learning_reports': reverse('admin-learning-reports'),
        'learning_settings': reverse('admin:learning_learningsettings_changelist'),
        'learning_notifications': reverse('admin:learning_trainingnotification_changelist'),
        'bookings_export': reverse('admin-learning-bookings-export'),
    }


def learning_dashboard_stats():
    today = timezone.localdate()
    confirmed_participants = TrainingBooking.objects.filter(
        status__in=(BookingStatus.CONFIRMED, BookingStatus.ATTENDED)
    ).aggregate(total=Sum('participants'))['total'] or 0
    return {
        'materials': Article.objects.exclude(format='tutorial').count(),
        'tutorials': Article.objects.filter(format='tutorial').count(),
        'programmes': TrainingProgramme.objects.count(),
        'upcoming_sessions': TrainingSession.objects.filter(
            date__gte=today,
            status__in=SESSION_OPEN_STATUSES,
        ).count(),
        'total_bookings': TrainingBooking.objects.count(),
        'pending_bookings': TrainingBooking.objects.filter(
            status=BookingStatus.PENDING
        ).count(),
        'confirmed_participants': confirmed_participants,
        'completed_sessions': TrainingSession.objects.filter(
            status=SessionStatus.COMPLETED
        ).count(),
        'videos': Video.objects.count(),
        'faqs': FAQ.objects.count(),
        'approval_required': LearningSettings.current().require_booking_approval,
    }


def learning_report_data():
    """Generate the learning report from real SQLite records."""
    statuses = {
        status: TrainingBooking.objects.filter(status=status).count()
        for status in BookingStatus.values
    }
    popular_programmes = list(
        TrainingProgramme.objects.annotate(
            bookings=Count('sessions__bookings'),
            participants=Sum(
                'sessions__bookings__participants',
                filter=None,
            ),
        )
        .order_by('-bookings', 'name')[:6]
    )

    today = timezone.localdate()
    month_keys = []
    year, month = today.year, today.month
    for _ in range(6):
        month_keys.append((year, month))
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    month_keys.reverse()

    bookings_by_month = list(
        TrainingBooking.objects.values_list('created_at', flat=True)
    )
    monthly = []
    for year_value, month_value in month_keys:
        count = sum(
            1
            for created in bookings_by_month
            if created.year == year_value and created.month == month_value
        )
        monthly.append({
            'label': timezone.datetime(year_value, month_value, 1).strftime('%b'),
            'count': count,
        })

    sessions = TrainingSession.objects.select_related('programme').filter(
        date__gte=today,
        status__in=SESSION_OPEN_STATUSES,
    ).order_by('date', 'start_time')[:8]
    upcoming_sessions = []
    for session in sessions:
        upcoming_sessions.append({
            'session': session,
            'seats_taken': session.seats_taken,
            'available_seats': session.available_seats,
            'capacity': session.max_participants,
        })

    return {
        'booking_statuses': statuses,
        'popular_programmes': popular_programmes,
        'monthly_bookings': monthly,
        'upcoming_sessions': upcoming_sessions,
        'total_participants': TrainingBooking.objects.aggregate(
            total=Sum('participants')
        )['total'] or 0,
        'active_participants': TrainingBooking.objects.filter(
            status__in=BOOKING_ACTIVE_STATUSES
        ).aggregate(total=Sum('participants'))['total'] or 0,
    }
