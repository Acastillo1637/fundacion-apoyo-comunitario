import base64
from smtplib import SMTPException
from unittest.mock import patch
from django.core.mail import EmailMessage
from django.test import SimpleTestCase, override_settings
from accounts.gmail_backend import EmailBackend


@override_settings(GMAIL_CLIENT_ID='client', GMAIL_CLIENT_SECRET='secret',
                   GMAIL_REFRESH_TOKEN='refresh', DEFAULT_FROM_EMAIL='sender@gmail.com')
class GmailBackendTests(SimpleTestCase):
    @patch.object(EmailBackend, '_post')
    def test_refresh_send_and_bcc(self, post):
        post.side_effect = [{'access_token': 'token', 'expires_in': 3600}, {'id': 'message'}]
        backend = EmailBackend()
        self.assertEqual(backend.send_messages([EmailMessage('Recuperar', 'enlace seguro',
            'sender@gmail.com', ['recipient@example.org'], bcc=['hidden@example.org'])]), 1)
        import json
        raw = json.loads(post.call_args.args[1])['raw']
        self.assertIn(b'Bcc: hidden@example.org', base64.urlsafe_b64decode(raw))
        self.assertIsNone(backend.connection)

    @patch.object(EmailBackend, '_post')
    def test_revocation_does_not_send_or_claim_success(self, post):
        post.side_effect = SMTPException('revoked')
        message = EmailMessage('Reset', 'body', 'sender@gmail.com', ['a@example.org'])
        with self.assertRaises(SMTPException):
            EmailBackend().send_messages([message])
        self.assertEqual(EmailBackend(fail_silently=True).send_messages([message]), 0)

    @patch.object(EmailBackend, '_post')
    def test_sender_override_rejected(self, post):
        with self.assertRaises(SMTPException):
            EmailBackend().send_messages([EmailMessage('Reset', 'body', 'other@gmail.com', ['a@example.org'])])
        post.assert_not_called()

    @override_settings(GMAIL_REFRESH_TOKEN='')
    def test_missing_credentials(self):
        with self.assertRaises(SMTPException):
            EmailBackend().open()
