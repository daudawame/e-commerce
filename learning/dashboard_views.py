"""Staff-only learning management pages in the existing admin dashboard."""

import csv

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from store.dashboard_data import build_dashboard_data, dashboard_links

from .dashboard_data import learning_dashboard_stats
from .forms import BookingLookupForm
from .models import (
    BookingStatus,
    TrainingBooking,
    TrainingNotification,
    TrainingProgramme,
    TrainingSession,
)

BOOKING_ACTIONS = {
    'approve': (BookingStatus.CONFIRMED, 'approved'),
    'reject': (BookingStatus.REJECTED, 'rejected'),
    'cancel': (BookingStatus.CANCELLED, 'cancelled'),
    'attend': (BookingStatus.ATTENDED, 'marked as attended'),
}


@staff_member_required
def learning_overview(request):
    context = build_dashboard_data()
    context['page_title'] = 'Learning overview'
    context['learning_stats'] = learning_dashboard_stats()
    context['upcoming_learning_sessions'] = (
        TrainingSession.objects.select_related('programme')
        .filter(date__gte=timezone.localdate())
        .order_by('date', 'start_time')[:6]
    )
    context['recent_bookings'] = (
        TrainingBooking.objects.select_related('session__programme')
        .order_by('-created_at')[:6]
    )
    context['learning_programmes'] = TrainingProgramme.objects.select_related(
        'category'
    ).order_by('-featured', 'name')[:5]
    return render(request, 'admin/learning_overview.html', context)


@staff_member_required
def booking_management(request):
    query = request.GET.get('q', '').strip()[:120]
    status = request.GET.get('status', '').strip()
    date_value = request.GET.get('date', '').strip()

    bookings = TrainingBooking.objects.select_related('session__programme').order_by(
        '-created_at'
    )
    if query:
        bookings = bookings.filter(
            Q(reference__icontains=query)
            | Q(full_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query)
            | Q(session__programme__name__icontains=query)
        )
    if status in BookingStatus.values:
        bookings = bookings.filter(status=status)
    if date_value:
        try:
            parsed_date = timezone.datetime.strptime(date_value, '%Y-%m-%d').date()
            bookings = bookings.filter(session__date=parsed_date)
        except ValueError:
            date_value = ''

    if request.method == 'POST':
        action = request.POST.get('action', '')
        booking_id = request.POST.get('booking_id', '')
        if action in BOOKING_ACTIONS and booking_id.isdigit():
            booking = get_object_or_404(TrainingBooking, pk=booking_id)
            new_status, label = BOOKING_ACTIONS[action]
            if booking.status != new_status:
                booking.status = new_status
                booking.save(update_fields=['status', 'updated_at'])
            messages.success(
                request,
                f'{booking.reference} was {label}. A website notice was saved.',
            )
        else:
            messages.error(request, 'That booking action could not be completed.')
        params = request.GET.copy()
        params.pop('page', None)
        target = reverse('admin-learning-bookings')
        if params:
            target = f'{target}?{params.urlencode()}'
        return redirect(target)

    context = build_dashboard_data()
    context.update({
        'page_title': 'Booking management',
        'bookings': bookings[:100],
        'booking_count': bookings.count(),
        'query': query,
        'status_filter': status,
        'date_filter': date_value,
        'status_choices': BookingStatus.choices,
        'lookup_form': BookingLookupForm(),
    })
    return render(request, 'admin/learning_bookings.html', context)


@staff_member_required
def learning_reports(request):
    from .dashboard_data import learning_report_data

    context = build_dashboard_data()
    context['page_title'] = 'Learning reports'
    context['learning_stats'] = learning_dashboard_stats()
    context.update(learning_report_data())
    return render(request, 'admin/learning_reports.html', context)


@staff_member_required
def export_bookings(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="malandula-training-bookings.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Reference', 'Created', 'Full name', 'Phone', 'Email', 'Programme',
        'Session', 'Session date', 'Participants', 'Training type',
        'Location', 'Status',
    ])
    for booking in TrainingBooking.objects.select_related(
        'session__programme'
    ).order_by('-created_at'):
        writer.writerow([
            booking.reference,
            booking.created_at.isoformat(),
            booking.full_name,
            booking.phone,
            booking.email,
            booking.session.programme.name,
            booking.session.title,
            booking.session.date.isoformat(),
            booking.participants,
            booking.get_training_type_display(),
            booking.location,
            booking.get_status_display(),
        ])
    return response


@staff_member_required
def notification_center(request):
    context = build_dashboard_data()
    context['page_title'] = 'Learning notifications'
    context['notifications'] = TrainingNotification.objects.select_related(
        'booking'
    ).order_by('-created_at')[:100]
    return render(request, 'admin/learning_notifications.html', context)
