from datetime import timedelta
from io import StringIO
from unittest.mock import patch
import smtplib

from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from . import test_registration_email as registration
from .models import RegistrationEmailDelivery
from .services.registration_emails import registration_recipients, send_registration_email


@override_settings(EMAIL_BACKEND=registration.LOCMEM,
    REGISTRATION_NOTIFICATION_EMAILS=['zavtoterra@yandex.ru'],
    REGISTRATION_NOTIFICATION_COPY_EMAILS=['avtoperm1@gmail.com'])
class RegistrationRecipientDeliveryTests(TestCase):
    setUp = registration.RegistrationEmailTests.setUp
    _register = registration.RegistrationEmailTests._register

    def test_primary_and_copy_are_accepted_and_recorded_independently(self):
        self.assertEqual(self._register().status_code, 201)
        self.assertEqual([message.to for message in mail.outbox], [['zavtoterra@yandex.ru'], ['avtoperm1@gmail.com']])
        item = RegistrationEmailDelivery.objects.get()
        self.assertIsNotNone(item.sent_at)
        self.assertEqual(item.delivered_recipients, registration_recipients())
        self.assertFalse(send_registration_email(item.client))
        self.assertEqual(len(mail.outbox), 2)

    def fail_mailbox(self, address):
        original = mail.EmailMultiAlternatives.send
        def send(message, *args, **kwargs):
            if message.to == [address]:
                raise smtplib.SMTPRecipientsRefused({address: (550, b'rejected')})
            return original(message, *args, **kwargs)
        return patch('django.core.mail.EmailMultiAlternatives.send', send)

    def test_failed_primary_does_not_block_copy_and_retry_does_not_duplicate_copy(self):
        with self.fail_mailbox('zavtoterra@yandex.ru'):
            self.assertEqual(self._register().status_code, 201)
        item = RegistrationEmailDelivery.objects.get()
        self.assertIsNone(item.sent_at)
        self.assertEqual(item.delivered_recipients, ['avtoperm1@gmail.com'])
        self.assertEqual(item.last_error, 'SMTPRecipientsRefused')
        call_command('retry_registration_emails', stdout=StringIO())
        item.refresh_from_db()
        self.assertIsNotNone(item.sent_at)
        self.assertEqual([message.to for message in mail.outbox], [['avtoperm1@gmail.com'], ['zavtoterra@yandex.ru']])
        self.assertEqual(item.last_error, '')

    def test_failed_copy_is_retried_without_resending_primary(self):
        with self.fail_mailbox('avtoperm1@gmail.com'):
            self._register()
        self.assertEqual(RegistrationEmailDelivery.objects.get().delivered_recipients, ['zavtoterra@yandex.ru'])
        call_command('retry_registration_emails', stdout=StringIO())
        self.assertEqual([message.to for message in mail.outbox], [['zavtoterra@yandex.ru'], ['avtoperm1@gmail.com']])

    @override_settings(REGISTRATION_NOTIFICATION_COPY_EMAILS=[' ZAVTOTERRA@yandex.ru ', 'avtoperm1@gmail.com', 'AVTOPERM1@gmail.com'])
    def test_recipients_are_deduplicated_case_insensitively(self):
        self._register()
        self.assertEqual(len(mail.outbox), 2)

    def test_expired_lease_recovers_only_unaccepted_mailbox(self):
        with self.fail_mailbox('avtoperm1@gmail.com'):
            self._register()
        item = RegistrationEmailDelivery.objects.get()
        item.locked_until = timezone.now() - timedelta(seconds=1)
        item.save()
        call_command('retry_registration_emails', stdout=StringIO())
        self.assertEqual(len(mail.outbox), 2)
        item.refresh_from_db()
        self.assertIsNotNone(item.sent_at)

    def test_zero_accepted_messages_remain_pending(self):
        with patch('django.core.mail.EmailMultiAlternatives.send', return_value=0):
            self.assertEqual(self._register().status_code, 201)
        item = RegistrationEmailDelivery.objects.get()
        self.assertIsNone(item.sent_at)
        self.assertEqual(item.delivered_recipients, [])
        self.assertEqual(item.last_error, 'RuntimeError')

    def test_diagnostic_sends_nothing_and_detects_missing_outbox(self):
        self._register()
        RegistrationEmailDelivery.objects.all().delete()
        mail.outbox = []
        output = StringIO()
        call_command('check_registration_notifications', stdout=output)
        self.assertIn('missing outbox: 1', output.getvalue())
        self.assertIn('avtoperm1@gmail.com', output.getvalue())
        self.assertNotIn('5556667778', output.getvalue())
        self.assertEqual(mail.outbox, [])

    def test_diagnostic_detects_console_backend_and_invalid_date(self):
        with self.settings(EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend'):
            with self.assertRaises(CommandError):
                call_command('check_registration_notifications', stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command('check_registration_notifications', since='invalid', stdout=StringIO())

    def test_smtp_diagnostic_does_not_send_and_sanitizes_errors(self):
        with self.settings(EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend'):
            with patch('django.core.mail.get_connection') as connection:
                output = StringIO()
                call_command('check_registration_notifications', smtp_check=True, stdout=output)
                self.assertIn('SMTP connection/authentication: OK', output.getvalue())
                connection.return_value.__enter__.return_value.send_messages.assert_not_called()
            with patch('django.core.mail.get_connection', side_effect=OSError('private-secret')):
                with self.assertRaises(CommandError) as error:
                    call_command('check_registration_notifications', smtp_check=True, stdout=StringIO())
                self.assertNotIn('private-secret', str(error.exception))
                self.assertIn('OSError', str(error.exception))
