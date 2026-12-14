"""Signal hooks for customer order notifications."""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Order
from .notifications import notify_order_status


@receiver(pre_save, sender=Order, dispatch_uid='store_order_previous_status')
def remember_previous_order_status(sender, instance, **kwargs):
    instance._previous_status = None
    if instance.pk:
        instance._previous_status = (
            Order.objects.filter(pk=instance.pk)
            .values_list('status', flat=True)
            .first()
        )


@receiver(post_save, sender=Order, dispatch_uid='store_order_status_notification')
def notify_order_status_change(sender, instance, created, **kwargs):
    previous_status = getattr(instance, '_previous_status', None)
    if not hasattr(instance, '_previous_status'):
        return
    if created:
        notify_order_status(instance, 'pending')
    elif previous_status != instance.status:
        notify_order_status(instance, instance.status)
    delattr(instance, '_previous_status')
