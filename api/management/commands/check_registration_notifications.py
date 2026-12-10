"""Inspect SMTP and recent registration outbox without sending email."""
import json
from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.utils import timezone
from django.utils.dateparse import parse_date

from api.models import ClientProfile, RegistrationEmailDelivery
from api.services.registration_emails import registration_recipients, NON_DELIVERY_BACKENDS


class Command(BaseCommand):
    help = 'Check registration recipients, pending deliveries and optionally SMTP login; sends no emails'

    def add_arguments(self, parser):
        parser.add_argument('--since', help='Recent app registrations from YYYY-MM-DD (default: last 2 days)')
        parser.add_argument('--smtp-check', action='store_true', help='Connect/authenticate to SMTP without sending messages')

    def handle(self, *args, **options):
        since = parse_date(options['since']) if options['since'] else timezone.localdate() - timedelta(days=2)
        if since is None:
            raise CommandError('--since must be YYYY-MM-DD')
        recipients = registration_recipients()
        self.stdout.write('Recipients: ' + ', '.join(recipients))
        self.stdout.write('Email backend: ' + settings.EMAIL_BACKEND)
        errors = []
        for address in recipients:
            try:
                validate_email(address)
            except ValidationError:
                errors.append('Invalid notification recipient')
        if settings.EMAIL_BACKEND in NON_DELIVERY_BACKENDS:
            errors.append('SMTP delivery is not configured (non-delivery email backend)')
        recent = ClientProfile.objects.filter(registration_source='app', created_at__date__gte=since)
        self.stdout.write(f'Registrations since {since}: {recent.count()}; missing outbox: {recent.filter(registration_email__isnull=True).count()}')
        for row in recent.order_by('-created_at').values('id', 'created_at', 'registration_email__sent_at',
                'registration_email__attempts', 'registration_email__last_error', 'registration_email__delivered_recipients')[:10]:
            self.stdout.write(json.dumps(row, ensure_ascii=False, default=str))
        queue = RegistrationEmailDelivery.objects.filter(sent_at__isnull=True)
        self.stdout.write(f'Pending: {queue.count()}; currently leased: {queue.filter(locked_until__gt=timezone.now()).count()}')
        for row in queue.order_by('pk').values('client_id', 'attempts', 'last_error', 'delivered_recipients')[:20]:
            self.stdout.write(json.dumps(row, ensure_ascii=False))
        if options['smtp_check'] and settings.EMAIL_BACKEND not in NON_DELIVERY_BACKENDS:
            if settings.EMAIL_BACKEND != 'django.core.mail.backends.smtp.EmailBackend':
                errors.append('--smtp-check requires the SMTP email backend')
            else:
                try:
                    with mail.get_connection() as connection:
                        self.stdout.write('SMTP connection/authentication: OK (no messages sent)')
                except Exception as exc:
                    errors.append('SMTP connection/authentication failed: ' + type(exc).__name__)
        if errors:
            raise CommandError('; '.join(sorted(set(errors))))
        self.stdout.write('Configuration checked. SMTP acceptance does not confirm mailbox delivery.')
