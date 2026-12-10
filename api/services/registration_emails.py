"""Persistent notification delivery, tracked independently for each mailbox."""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.validators import validate_email
from django.db.models import F, Q
from django.utils import timezone

from api.models import RegistrationEmailDelivery

logger = logging.getLogger(__name__)
NON_DELIVERY_BACKENDS = {
    'django.core.mail.backends.console.EmailBackend',
    'django.core.mail.backends.dummy.EmailBackend',
    'django.core.mail.backends.filebased.EmailBackend',
}


def registration_recipients():
    primary = getattr(settings, 'REGISTRATION_NOTIFICATION_EMAILS', None) or ['zavtoterra@yandex.ru']
    copies = getattr(settings, 'REGISTRATION_NOTIFICATION_COPY_EMAILS', [])
    result = []
    seen = set()
    for raw in list(primary) + list(copies):
        address = str(raw).strip()
        if address.casefold() not in seen:
            result.append(address)
            seen.add(address.casefold())
    return result


def send_registration_email(client):
    delivery, _ = RegistrationEmailDelivery.objects.get_or_create(client=client)
    now = timezone.now()
    recipients = registration_recipients()
    # No database transaction stays open while SMTP is running. Use a unique
    # lease value to prevent a stale worker from overwriting a newer claim.
    lease = now + timedelta(seconds=max(settings.EMAIL_TIMEOUT * (len(recipients) + 2), 300))
    claimed = RegistrationEmailDelivery.objects.filter(pk=delivery.pk, sent_at__isnull=True).filter(
        Q(locked_until__isnull=True) | Q(locked_until__lte=now)
    ).update(locked_until=lease, attempts=F('attempts') + 1)
    if not claimed:
        return False
    delivery.refresh_from_db()
    owned = RegistrationEmailDelivery.objects.filter(pk=delivery.pk, locked_until=lease)
    delivered = list(delivery.delivered_recipients)
    accepted = {address.casefold() for address in delivered}
    errors = []
    from api.views import _deliver_registration_email
    for address in recipients:
        if address.casefold() in accepted:
            continue
        try:
            validate_email(address)
            if settings.EMAIL_BACKEND in NON_DELIVERY_BACKENDS:
                raise RuntimeError('SMTP delivery is not configured')
            if _deliver_registration_email(client, recipients=[address]) != 1:
                raise RuntimeError('Email backend did not accept the message')
        except Exception as exc:
            # No email body, SMTP credentials or personal data in the outbox.
            errors.append(type(exc).__name__)
            logger.exception('Registration email remains queued: client=%s', client.pk)
            continue
        delivered.append(address)
        accepted.add(address.casefold())
        if not owned.update(delivered_recipients=delivered):
            return False
    complete = not errors and all(address.casefold() in accepted for address in recipients)
    updated = owned.update(sent_at=timezone.now() if complete else None, locked_until=None,
                           last_error=', '.join(sorted(set(errors))))
    return complete and bool(updated)
