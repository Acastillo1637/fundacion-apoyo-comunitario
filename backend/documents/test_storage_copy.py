import hashlib
import io
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import TestCase

from volunteers.models import DocumentType
from volunteers.tests import make_profile
from .models import VolunteerDocument


class DocumentCopyTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = b'%PDF-synthetic-copy-test'
        self.name = 'a' * 32 + '.pdf'
        self.document = VolunteerDocument.objects.create(profile=make_profile('copy-test@example.org'),
            document_type=DocumentType.objects.create(name='Copia ficticia'), version=1,
            storage_key=self.name, size=len(self.data), checksum=hashlib.sha256(self.data).hexdigest(),
            mime_type='application/pdf', scan_status='not_scanned')
        (self.root/self.name).write_bytes(self.data)

    def test_default_is_offline_and_preserves_original_and_scan_status(self):
        with patch('documents.management.commands.copy_documents_to_supabase.SupabasePrivateStorage') as storage:
            call_command('copy_documents_to_supabase', source_dir=self.root, stdout=io.StringIO())
            storage.assert_not_called()
        self.document.refresh_from_db()
        self.assertEqual(self.document.scan_status, 'not_scanned')
        self.assertEqual((self.root/self.name).read_bytes(), self.data)

    def test_integrity_mismatch_stops_before_remote_copy(self):
        (self.root/self.name).write_bytes(b'changed')
        with self.assertRaises(CommandError):
            call_command('copy_documents_to_supabase', source_dir=self.root, stdout=io.StringIO())

    def test_explicit_subset_recovers_only_requested_originals(self):
        VolunteerDocument.objects.create(profile=self.document.profile, document_type=self.document.document_type,
            version=2, storage_key='b'*32+'.pdf', size=20, checksum='0'*64,
            mime_type='application/pdf', scan_status='not_scanned')
        call_command('copy_documents_to_supabase', source_dir=self.root,
                     document_id=[str(self.document.pk)], stdout=io.StringIO())
        with self.assertRaises(CommandError):
            call_command('copy_documents_to_supabase', source_dir=self.root,
                         document_id=['00000000-0000-0000-0000-000000000001'], stdout=io.StringIO())

    def test_apply_verifies_the_remote_copy_and_repeated_runs_do_not_upload_again(self):
        with patch('documents.management.commands.copy_documents_to_supabase.SupabasePrivateStorage') as factory:
            storage = factory.return_value
            storage.open.side_effect = [FileNotFoundError(), io.BytesIO(self.data), io.BytesIO(self.data)]
            call_command('copy_documents_to_supabase', source_dir=self.root, apply=True, stdout=io.StringIO())
            call_command('copy_documents_to_supabase', source_dir=self.root, apply=True, stdout=io.StringIO())
            storage.save.assert_called_once()
        self.document.refresh_from_db()
        self.assertEqual(self.document.storage_key, self.name)
        self.assertEqual(self.document.scan_status, 'not_scanned')
        self.assertTrue((self.root/self.name).exists())
