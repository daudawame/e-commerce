"""Learning signals: customer notices follow real database changes."""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import (
    BookingStatus,
    SessionStatus,
    TrainingBooking,
    TrainingSession,
)
from .notifications import notify_booking_event, notify_bookings_of_session_change


@receiver(pre_save, sender=TrainingBooking)
def remember_previous_booking_status(sender, instance, **kwargs):
    instance._previous_booking_status = None
    if instance.pk:
        instance._previous_booking_status = (
            TrainingBooking.objects.filter(pk=instance.pk)
            .values_list('status', flat=True)
            .first()
        )


@receiver(post_save, sender=TrainingBooking)
def notify_booking_creation_or_status_change(sender, instance, created, **kwargs):
    if created:
        notify_booking_event(instance, 'received')
        return
    previous = getattr(instance, '_previous_booking_status', None)
    if previous and previous != instance.status:
        notify_booking_event(instance, instance.status)


@receiver(pre_save, sender=TrainingSession)
def remember_previous_session_details(sender, instance, **kwargs):
    instance._previous_session = None
    if instance.pk:
        instance._previous_session = (
            TrainingSession.objects.filter(pk=instance.pk)
            .values('date', 'start_time', 'end_time', 'location', 'status')
            .first()
        )


@receiver(post_save, sender=TrainingSession)
def notify_session_changes(sender, instance, created, **kwargs):
    if created:
        return
    previous = getattr(instance, '_previous_session', None)
    if not previous:
        return

    changed = any(
        previous[field] != getattr(instance, field)
        for field in ('date', 'start_time', 'end_time', 'location')
    )
    if changed:
        notify_bookings_of_session_change(
            instance,
            'rescheduled',
            extra_message=(
                f'New details: {instance.date:%d %B %Y}, '
                f'{instance.start_time:%H:%M}–{instance.end_time:%H:%M}, {instance.location}.'
            ),
        )

    if previous['status'] != instance.status:
        if instance.status == SessionStatus.CANCELLED:
            notify_bookings_of_session_change(
                instance,
                'cancelled',
                extra_message='This session will not take place. We are sorry for the inconvenience.',
            )
        elif instance.status == SessionStatus.COMPLETED:
            notify_bookings_of_session_change(instance, 'completed')


# Keep this import explicit: it documents that rejected and attended bookings
# use the same notification path as approvals.
NOTIFIED_BOOKING_STATUSES = (
    BookingStatus.CONFIRMED,
    BookingStatus.REJECTED,
    BookingStatus.ATTENDED,
    BookingStatus.CANCELLED,
)
