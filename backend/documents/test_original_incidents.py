import io
from unittest.mock import patch, MagicMock
from django.core.management import call_command, CommandError
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.utils import timezone
from accounts.models import AuditEvent
from volunteers.tests import make_profile
from volunteers.models import DocumentType
from documents.models import VolunteerDocument
from activities.test_participation import event_fixture, available
from activities.participation import eligibility, prepare_eligibility


class OriginalIncidentTests(TestCase):
    def setUp(self):
        self.profile = make_profile('incident-owner@example.org')
        self.actor = make_profile('incident-reviewer@example.org').user
        self.actor.user_permissions.add(Permission.objects.get(codename='review_volunteerdocument'))
        self.document = VolunteerDocument.objects.create(profile=self.profile,
            document_type=DocumentType.objects.create(name='Certificado'), version=1,
            storage_key='a'*32+'.pdf', size=10, checksum='b'*64, mime_type='application/pdf',
            status='rejected', observation='Observación original', scan_status='not_scanned')

    def mark(self, **options):
        call_command('mark_original_unavailable', document_id=[str(self.document.pk)],
                     actor_email=self.actor.email, stdout=io.StringIO(), **options)

    @patch('documents.management.commands.mark_original_unavailable.private_storage')
    def test_incident_is_idempotent_and_preserves_history(self, storage):
        storage.return_value.open.side_effect = FileNotFoundError()
        self.mark()
        self.document.refresh_from_db()
        self.assertIsNone(self.document.original_unavailable_at)
        self.mark(apply=True)
        self.mark(apply=True)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, 'rejected')
        self.assertEqual(self.document.observation, 'Observación original')
        self.assertEqual(self.document.original_unavailable_by, self.actor)
        self.assertEqual(AuditEvent.objects.filter(action='document.original_unavailable').count(), 1)

    @patch('documents.management.commands.mark_original_unavailable.private_storage')
    def test_existing_file_or_storage_failure_cannot_be_marked_missing(self, storage):
        for failure in [None, RuntimeError('unavailable')]:
            storage.return_value.open.side_effect = failure
            storage.return_value.open.return_value = MagicMock()
            with self.assertRaises(CommandError):
                self.mark(apply=True)
        self.document.refresh_from_db()
        self.assertIsNone(self.document.original_unavailable_at)

    def test_matching_excludes_even_previously_approved_missing_original(self):
        event, position = event_fixture()
        available(self.profile, event)
        position.required_documents.add(self.document.document_type)
        self.document.status = 'validated'
        self.document.scan_status = 'clean'
        self.document.original_unavailable_at = timezone.now()
        self.document.save()
        prepare_eligibility([self.profile], [position])
        self.assertTrue(any('document' in reason.lower() for reason in eligibility(self.profile, position, prepared=True)))
