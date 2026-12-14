"""Website-first learning notifications with an explicit email opt-in.

A notification is always stored on the website where the customer can find it
using their booking reference and phone number. An email record is created only
when both Django's email feature flag and the administrator's learning setting
are enabled, and ``email_sent`` reflects the actual send result. Nothing in
this module ever claims a message was delivered when no service was called.
"""

from django.conf import settings
from django.core.mail import EmailMessage
from django.urls import reverse

from .models import BookingStatus, LearningSettings, TrainingNotification

BOOKING_EVENTS = {
    'received': (
        'Booking received',
        'Thank you. We have received your training booking and will review it shortly.',
    ),
    BookingStatus.PENDING: (
        'Booking received',
        'Your booking is waiting for approval. We will update you after review.',
    ),
    BookingStatus.CONFIRMED: (
        'Booking confirmed',
        'Your training booking has been confirmed. Please arrive a few minutes early.',
    ),
    BookingStatus.REJECTED: (
        'Booking could not be confirmed',
        'Unfortunately we could not confirm this booking. Please contact us for alternatives.',
    ),
    BookingStatus.CANCELLED: (
        'Booking cancelled',
        'This booking has been cancelled. Contact us if you need help with another session.',
    ),
    BookingStatus.ATTENDED: (
        'Attendance confirmed',
        'Thank you for attending. We hope the training was useful to you.',
    ),
    'rescheduled': (
        'Session rescheduled',
        'The date, time or venue of your training session has changed. Check the latest details.',
    ),
    'approaching': (
        'Your session is approaching',
        'Your training session is coming up soon. Please check your booking details.',
    ),
    'completed': (
        'Session completed',
        'Your training session has been marked as completed. Thank you for joining us.',
    ),
}

BOOKING_EVENT_KINDS = {
    'received': TrainingNotification.Kind.RECEIVED,
    BookingStatus.PENDING: TrainingNotification.Kind.RECEIVED,
    BookingStatus.CONFIRMED: TrainingNotification.Kind.APPROVED,
    BookingStatus.REJECTED: TrainingNotification.Kind.REJECTED,
    BookingStatus.CANCELLED: TrainingNotification.Kind.CANCELLED,
    BookingStatus.ATTENDED: TrainingNotification.Kind.COMPLETED,
    'rescheduled': TrainingNotification.Kind.RESCHEDULED,
    'approaching': TrainingNotification.Kind.APPROACHING,
    'completed': TrainingNotification.Kind.COMPLETED,
}


def email_delivery_enabled():
    """Both the deployment and the administrator must opt in to email."""
    return bool(
        getattr(settings, 'EMAIL_NOTIFICATIONS_ENABLED', False)
        and LearningSettings.current().email_notifications_enabled
    )


def _context_lines(booking):
    session = booking.session
    return [
        f'Programme: {session.programme.name}',
        f'Session: {session.title}',
        f'Date: {session.date:%d %B %Y}',
        f'Time: {session.start_time:%H:%M} – {session.end_time:%H:%M}',
        f'Location: {session.location}',
        f'Booking reference: {booking.reference}',
    ]


def notify_booking_event(booking, event, extra_message=''):
    """Create a website notice and, when configured, attempt an email."""
    title, message = BOOKING_EVENTS.get(event, (str(event).title(), str(event)))
    if extra_message:
        message = f'{message} {extra_message.strip()}'
    details = '\n'.join(_context_lines(booking))
    full_message = f'{message}\n\n{details}'

    website_notice = TrainingNotification.objects.create(
        booking=booking,
        kind=BOOKING_EVENT_KINDS.get(event, TrainingNotification.Kind.RECEIVED),
        channel=TrainingNotification.Channel.WEBSITE,
        title=title,
        message=full_message,
        delivery_note='Saved on this website — check using your reference and phone number.',
    )

    if not email_delivery_enabled() or not booking.email:
        return website_notice

    email_notice = TrainingNotification.objects.create(
        booking=booking,
        kind=website_notice.kind,
        channel=TrainingNotification.Channel.EMAIL,
        title=title,
        message=full_message,
        delivery_note='No email delivery confirmed.',
    )
    status_url = reverse('learning:booking_status')
    body = (
        f'Hello {booking.full_name},\n\n{full_message}\n\n'
        f'Check your booking any time at {status_url}.\n'
        'If you did not request this message, please contact Malandula Enterprise.\n'
    )
    email = EmailMessage(
        subject=f'Malandula Enterprise: {title}',
        body=body,
        to=[booking.email],
    )
    try:
        sent = email.send(fail_silently=True) > 0
    except Exception:
        sent = False
    email_notice.email_sent = sent
    email_notice.delivery_note = (
        'Email sent successfully.' if sent else 'Email could not be sent — no delivery confirmed.'
    )
    email_notice.save(update_fields=['email_sent', 'delivery_note'])
    return website_notice


def notify_bookings_of_session_change(session, event, extra_message=''):
    """Notify every active participant when a session changes."""
    from .models import BOOKING_ACTIVE_STATUSES

    notices = []
    for booking in session.bookings.filter(status__in=BOOKING_ACTIVE_STATUSES).select_related(
        'session__programme'
    ):
        notices.append(notify_booking_event(booking, event, extra_message))
    return notices
