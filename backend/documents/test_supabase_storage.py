import io
import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.test import SimpleTestCase, override_settings

from .storage import private_storage
from .supabase_storage import NoRedirects, StorageUnavailable, SupabasePrivateStorage

NAME = 'a' * 32 + '.pdf'


@override_settings(DOCUMENT_STORAGE_BACKEND='supabase', SUPABASE_URL='https://project-test.supabase.co',
    SUPABASE_SERVICE_ROLE_KEY='test-only-service-role-never-real', SUPABASE_PRIVATE_BUCKET='volunteer-documents')
class SupabaseStorageTests(SimpleTestCase):
    def setUp(self):
        self.storage = private_storage()

    def response(self, body):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = body
        return response

    def private_response(self):
        return self.response(json.dumps({'id':'volunteer-documents', 'public':False}).encode())

    def test_upload_is_private_authenticated_immutable_and_uses_uuid_key(self):
        with patch.object(self.storage.client, 'open', side_effect=[self.private_response(), self.response(b'{}')]) as send:
            self.assertEqual(self.storage.save(NAME, ContentFile(b'%PDF-test')), NAME)
            request = send.call_args_list[1].args[0]
            self.assertEqual(request.get_method(), 'POST')
            self.assertEqual(request.full_url, f'https://project-test.supabase.co/storage/v1/object/volunteer-documents/{NAME}')
            self.assertEqual(request.get_header('Authorization'), 'Bearer test-only-service-role-never-real')
            self.assertEqual(request.get_header('X-upsert'), 'false')
            self.assertEqual(request.get_header('Content-type'), 'application/pdf')

    def test_download_returns_bytes_not_a_public_or_signed_url(self):
        with patch.object(self.storage.client, 'open', side_effect=[self.private_response(), self.response(b'%PDF-private')]) as send:
            with self.storage.open(NAME) as file:
                self.assertEqual(file.read(), b'%PDF-private')
            self.assertIn('/object/authenticated/', send.call_args.args[0].full_url)

    def test_public_bucket_and_missing_privacy_flag_are_rejected_before_upload(self):
        for metadata in [{'id':'volunteer-documents','public':True}, {'id':'volunteer-documents'}, []]:
            with self.subTest(metadata=metadata), patch.object(self.storage.client, 'open', return_value=self.response(json.dumps(metadata).encode())) as send:
                with self.assertRaises(StorageUnavailable):
                    self.storage.save(NAME, ContentFile(b'private'))
                self.assertEqual(send.call_count, 1)

    def test_paths_and_urls_cannot_be_used_as_storage_keys(self):
        for name in ['../secret.pdf', 'https://evil.test/file', '/absolute.pdf', 'private/file.pdf', '']:
            with self.subTest(name=name), patch.object(self.storage.client, 'open') as send:
                with self.assertRaises(StorageUnavailable):
                    self.storage.open(name)
                send.assert_not_called()

    def test_provider_errors_do_not_expose_secrets_or_response_bodies(self):
        for code in [301, 403, 429, 500]:
            with self.subTest(code=code), patch.object(self.storage.client, 'open', side_effect=HTTPError('https://example.test', code, 'PRIVATE-ERROR', {}, io.BytesIO(b'SECRET'))):
                with self.assertRaises(StorageUnavailable) as raised:
                    self.storage.check_private_bucket()
                self.assertNotIn('SECRET', str(raised.exception))
                self.assertNotIn('PRIVATE-ERROR', str(raised.exception))
        self.assertIsNone(NoRedirects().redirect_request(None, None, 302, '', {}, 'https://evil.test'))

    def test_missing_file_has_a_distinct_not_found_result(self):
        missing = HTTPError('https://example.test', 404, 'Not found', {}, None)
        with patch.object(self.storage.client, 'open', side_effect=[self.private_response(), missing]):
            with self.assertRaises(FileNotFoundError):
                self.storage.open(NAME)

    def test_wrapped_object_not_found_is_distinct_from_other_bad_requests(self):
        for error, expected in [('not_found', FileNotFoundError), ('AccessDenied', StorageUnavailable)]:
            body = json.dumps({'statusCode': '404', 'error': error, 'message': 'Object not found'}).encode()
            missing = HTTPError('https://example.test', 400, 'Bad request', {}, io.BytesIO(body))
            with self.subTest(error=error), patch.object(self.storage.client, 'open', side_effect=missing):
                with self.assertRaises(expected):
                    self.storage.request('GET', '/object/authenticated/bucket/'+NAME, missing_ok=True)

    @override_settings(DOCUMENT_MAX_BYTES=4)
    def test_upload_and_download_are_bounded(self):
        with patch.object(self.storage.client, 'open', return_value=self.private_response()) as send:
            with self.assertRaises(StorageUnavailable):
                self.storage.save(NAME, ContentFile(b'12345'))
            self.assertEqual(send.call_count, 1)
        with patch.object(self.storage.client, 'open', side_effect=[self.private_response(), self.response(b'12345')]):
            with self.assertRaises(StorageUnavailable):
                self.storage.open(NAME)

    def test_delete_is_limited_to_the_exact_key(self):
        with patch.object(self.storage.client, 'open', side_effect=[self.private_response(), self.response(b'[]')]) as send:
            self.storage.delete(NAME)
            request = send.call_args.args[0]
            self.assertEqual(request.get_method(), 'DELETE')
            self.assertEqual(json.loads(request.data), {'prefixes':[NAME]})

    def test_only_the_project_https_origin_is_allowed(self):
        for value in ['http://project-test.supabase.co','https://evil.test','https://project-test.supabase.co/path',
                      'https://user:secret@project-test.supabase.co','https://project-test.supabase.co?secret=1']:
            with self.subTest(value=value), override_settings(SUPABASE_URL=value):
                with self.assertRaises(ImproperlyConfigured):
                    SupabasePrivateStorage()
