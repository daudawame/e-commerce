"""Website-first customer notifications with an explicit email opt-in.

Messages are stored against the customer account so they can be seen on the
site. Email is attempted only when ``EMAIL_NOTIFICATIONS_ENABLED`` is True and
the customer has an email address. No messaging service is implied: WhatsApp
is offered only as a click-to-chat link in templates.
"""

from django.conf import settings
from django.core.mail import EmailMessage
from django.urls import reverse

from .models import CustomerNotification


ORDER_STATUS_MESSAGES = {
    'pending': (
        'Order received',
        'We have received your order. You can track its progress at any time.',
    ),
    'confirmed': (
        'Order confirmed',
        'Your order has been confirmed and is being prepared.',
    ),
    'processing': (
        'Order being processed',
        'Your order is being processed.',
    ),
    'ready': (
        'Order ready for delivery',
        'Your order is packed and ready for delivery.',
    ),
    'dispatched': (
        'Order dispatched',
        'Your order has left us. Please use the tracking page for the latest delivery status.',
    ),
    'delivered': (
        'Order delivered',
        'Your order has been marked as delivered. Thank you for shopping with Malandula Enterprise.',
    ),
    'cancelled': (
        'Order cancelled',
        'Your order has been cancelled. Contact us if you need help with this order.',
    ),
}


def email_notifications_enabled():
    return bool(getattr(settings, 'EMAIL_NOTIFICATIONS_ENABLED', False))


def create_notification(
    user,
    title,
    message,
    order=None,
    kind='order',
    related_url='',
):
    """Create an on-site notification when a registered customer is known."""
    if not user or not getattr(user, 'is_authenticated', False):
        return None
    return CustomerNotification.objects.create(
        user=user,
        order=order,
        kind=kind,
        title=title,
        message=message,
        related_url=related_url,
    )


def send_notification_email(notification):
    """Send a notification email only when the site has explicitly opted in."""
    if not email_notifications_enabled():
        return False
    user = notification.user
    if not user.email:
        return False
    subject = f'Malandula Enterprise: {notification.title}'
    body = (
        f'Hello {user.get_username()},\n\n'
        f'{notification.message}\n\n'
        'Visit the website to see the latest updates.\n'
    )
    message = EmailMessage(
        subject=subject,
        body=body,
        to=[user.email],
    )
    try:
        return message.send(fail_silently=True) > 0
    except Exception:
        return False


def notify_order_status(order, status=None):
    """Record an order update and optionally email the registered customer."""
    status = status or order.status
    details = ORDER_STATUS_MESSAGES.get(status)
    if not details:
        return None
    title, message = details
    url = ''
    if order.user_id:
        url = reverse('store:order_detail', args=[order.reference])
    notification = create_notification(
        user=order.user,
        title=title,
        message=message,
        order=order,
        kind='order',
        related_url=url,
    )
    if notification:
        send_notification_email(notification)
    return notification
