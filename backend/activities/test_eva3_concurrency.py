"""Real independent PostgreSQL transactions; no external services or live data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, connections
from django.test import Client, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from accounts.models import AuditEvent, User, VolunteerProfile
from documents.models import VolunteerDocument
from volunteers.models import DocumentType, Skill
from volunteers.tests import make_profile
from .models import ContactChange, ContactInvitation, Event, EventTransition, MatchingPolicy, MatchingPolicyChange, Participation
from .test_participation import authenticate_operator, available, event_fixture


@skipUnless(connection.vendor == 'postgresql', 'Concurrencia EVA 3 requiere PostgreSQL real')
@override_settings(DEBUG=True, DOCUMENT_SCAN_REQUIRED=False)
class Eva3ConcurrencyTests(TransactionTestCase):
    def setUp(self):
        MatchingPolicy.objects.get_or_create(pk=1)
        self.event, self.position = event_fixture()
        self.operator = User.objects.create_user('operator-eva3@example.org')
        self.operator.user_permissions.add(*Permission.objects.filter(codename__in=[
            'manage_operations', 'manage_accounts', 'review_volunteerdocument']))
        self.profile = make_profile('volunteer-eva3@example.org')
        available(self.profile, self.event)

    def operator_client(self):
        client = Client()
        authenticate_operator(client, self.operator)
        return client

    def race(self, *jobs):
        barrier = Barrier(len(jobs))
        def execute(job):
            try:
                barrier.wait(timeout=15)
                return job()
            finally:
                connections['default'].close()
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            return list(pool.map(execute, jobs))

    def test_duplicate_registration_has_one_user_profile_and_email(self):
        payload = dict(email='race-register@example.org', password='Eva3-private-local-password-229!',
            first_name='Persona', last_name='Ficticia', adult=True, privacy=True, whatsapp=True,
            phone='912345678', commune='Santiago')
        clients = [Client(), Client()]
        responses = self.race(*(lambda c=c: c.post('/api/register/', payload, content_type='application/json') for c in clients))
        self.assertEqual(sorted(r.status_code for r in responses), [201, 409])
        self.assertEqual(User.objects.filter(email=payload['email']).count(), 1)
        self.assertEqual(EmailAddress.objects.filter(email=payload['email']).count(), 1)
        self.assertEqual(VolunteerProfile.objects.filter(user__email=payload['email']).count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action='account.registered').count(), 1)

    def test_duplicate_contacts_have_one_followup_and_one_creation_audit(self):
        url = f'/api/activities/operations/events/{self.event.pk}/contacts/'
        clients = [self.operator_client(), self.operator_client()]
        payload = {'profile_id': self.profile.pk, 'position_id': self.position.pk}
        responses = self.race(*(lambda c=c: c.post(url, payload, content_type='application/json') for c in clients))
        self.assertEqual(sorted(r.status_code for r in responses), [200, 201])
        self.assertEqual(ContactInvitation.objects.count(), 1)
        self.assertEqual(ContactChange.objects.filter(action='created').count(), 1)

    def test_primary_and_backup_invitation_race_cannot_duplicate_participation(self):
        url = f'/api/activities/operations/events/{self.event.pk}/participants/'
        clients = [self.operator_client(), self.operator_client()]
        jobs = [lambda c=c, assignment=a: c.post(url, {'position_id': self.position.pk,
            'profile_id': self.profile.pk, 'assignment': assignment}, content_type='application/json')
            for c, a in zip(clients, ['primary', 'backup'])]
        responses = self.race(*jobs)
        self.assertEqual(sorted(r.status_code for r in responses), [201, 409])
        self.assertEqual(Participation.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action='participation.invited').count(), 1)

    def test_cancel_and_confirm_same_revision_cannot_both_commit(self):
        item = Participation.objects.create(event=self.event, position=self.position, profile=self.profile, status='applied')
        clients = [self.operator_client(), self.operator_client()]
        responses = self.race(*(lambda c=c, a=a: c.post(f'/api/activities/participations/{item.pk}/decision/',
            {'revision': 0, 'action': a}, content_type='application/json') for c, a in zip(clients, ['confirm', 'cancel'])))
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        item.refresh_from_db()
        self.assertEqual(item.revision, 1)
        self.assertIn(item.status, ['confirmed', 'cancelled'])
        self.assertLessEqual(Participation.objects.filter(status='confirmed', assignment='primary').count(), self.position.capacity)

    def test_opposite_document_reviews_keep_only_first_decision(self):
        kind = DocumentType.objects.create(name='Documento EVA3')
        doc = VolunteerDocument.objects.create(profile=self.profile, document_type=kind, version=1,
            storage_key='fictitious-no-file', mime_type='application/pdf', size=10, checksum='a'*64, scan_status='clean')
        clients = [self.operator_client(), self.operator_client()]
        responses = self.race(*(lambda c=c, decision=d: c.post(f'/api/documents/{doc.pk}/review/',
            {'decision': decision, 'observation': 'Revisión ficticia concurrente'}, content_type='application/json')
            for c, d in zip(clients, ['validated', 'rejected'])))
        self.assertEqual(sorted(r.status_code for r in responses), [200, 400])
        doc.refresh_from_db()
        self.assertIn(doc.status, ['validated', 'rejected'])
        self.assertEqual(AuditEvent.objects.filter(action__in=['document.validated', 'document.rejected']).count(), 1)

    def test_repeated_application_creates_no_duplicate_or_second_notification(self):
        client = Client(); client.force_login(self.profile.user)
        payload = {'position_id': self.position.pk}
        first = client.post('/api/activities/participations/', payload, content_type='application/json')
        second = client.post('/api/activities/participations/', payload, content_type='application/json')
        self.assertEqual([first.status_code, second.status_code], [201, 409])
        self.assertEqual(Participation.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action='participation.applied').count(), 1)

    def test_simultaneous_event_creation_with_same_key_is_one_event(self):
        from .services import event_data
        detail = event_data(self.event, private=True)
        skill = Skill.objects.create(name='Habilidad idempotente EVA3')
        payload = {key: detail[key] for key in ['date','start_time','end_time','address','commune']}
        payload.update(title='Creación idempotente EVA3', public_description='Convocatoria ficticia para verificar repetición concurrente.',
            positions=[{'name':'Apoyo', 'capacity':1, 'required_skills':[skill.pk], 'desired_skills':[], 'required_documents':[], 'required_professions':[]}])
        url = f'/api/activities/operations/requests/{self.event.request_id}/events/'
        key = str(uuid4()); clients = [self.operator_client(), self.operator_client()]
        responses = self.race(*(lambda c=c: c.post(url, payload, content_type='application/json', HTTP_IDEMPOTENCY_KEY=key) for c in clients))
        self.assertEqual([r.status_code for r in responses], [201, 201])
        self.assertEqual(responses[0].json()['id'], responses[1].json()['id'])
        self.assertEqual(Event.objects.filter(creation_key=key).count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action='event.created').count(), 1)
        response = clients[0].post(url, {**payload, 'title':'Contenido distinto con la misma clave'}, content_type='application/json', HTTP_IDEMPOTENCY_KEY=key)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Event.objects.filter(creation_key=key).count(), 1)

    def test_previous_release_inserts_can_omit_the_new_columns(self):
        identifier = uuid4()
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO volunteers_skill (name, description, is_active) VALUES (%s,%s,%s) RETURNING revision',
                ['EVA3 compatibilidad anterior', '', True])
            self.assertEqual(cursor.fetchone(), (0,))
            cursor.execute('INSERT INTO activities_event '
                '(id, request_id, title, public_description, starts_at, ends_at, address, commune, internal_notes, is_remote, status, revision, created_at) '
                'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING creation_key, creation_fingerprint',
                [identifier, self.event.request_id, 'EVA3 código anterior', 'Datos ficticios de compatibilidad',
                 self.event.starts_at, self.event.ends_at, 'Referencia ficticia', 'Santiago', '', False, 'draft', 0, timezone.now()])
            self.assertEqual(cursor.fetchone(), (None, ''))
        self.assertEqual(Event.objects.get(pk=identifier).creation_fingerprint, '')

    def test_manual_and_automatic_finalization_create_one_transition(self):
        from .services import finalize_expired_events
        self.event.starts_at = timezone.now() - timedelta(hours=2)
        self.event.ends_at = timezone.now() - timedelta(hours=1)
        self.event.save(update_fields=['starts_at', 'ends_at'])
        client = self.operator_client()
        responses = self.race(lambda: client.post(f'/api/activities/operations/events/{self.event.pk}/transition/',
            {'revision': 0, 'status': 'finished'}, content_type='application/json'), finalize_expired_events)
        self.assertIn(responses[0].status_code, [200, 409])
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, 'finished')
        self.assertEqual(self.event.revision, 1)
        self.assertEqual(EventTransition.objects.filter(event=self.event).count(), 1)

    def test_automatic_finalization_uses_bounded_queries_and_preserves_each_audit(self):
        from .services import finalize_expired_events
        counts = []
        for size in [1, 20]:
            Event.objects.bulk_create([Event(request=self.event.request, title='EVA3 lote', public_description='Lote ficticio',
                starts_at=timezone.now()-timedelta(hours=2), ends_at=timezone.now()-timedelta(hours=1),
                commune='Santiago', address='Referencia ficticia', status='open') for _ in range(size)])
            with CaptureQueriesContext(connection) as queries:
                finalize_expired_events()
            counts.append(len(queries))
        self.assertEqual(counts[0], counts[1])
        # One non-locking probe avoids a transaction on ordinary list reads;
        # the rare closing path then locks and rechecks the same conditions.
        self.assertLessEqual(counts[1], 7)
        self.assertEqual(Event.objects.filter(title='EVA3 lote',status='finished',revision=1).count(),21)
        self.assertEqual(EventTransition.objects.filter(event__title='EVA3 lote').count(),21)
        self.assertEqual(AuditEvent.objects.filter(action='event.finished.automatic').count(),21)

    def test_list_without_expired_events_needs_no_transaction_or_locks(self):
        from .services import finalize_expired_events
        with CaptureQueriesContext(connection) as queries:
            finalize_expired_events()
        self.assertEqual(len(queries), 1)
        self.assertNotIn('FOR UPDATE', queries[0]['sql'])
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, 'open')

    def test_parallel_matching_returns_same_ranking_without_mutating(self):
        clients = [self.operator_client(), self.operator_client()]
        url = f'/api/activities/operations/events/{self.event.pk}/positions/{self.position.pk}/candidates/'
        responses = self.race(*(lambda c=c: c.get(url) for c in clients))
        self.assertEqual([r.status_code for r in responses], [200, 200])
        self.assertEqual(responses[0].json(), responses[1].json())
        self.assertFalse(Participation.objects.exists())
        self.assertFalse(ContactInvitation.objects.exists())

    def test_parallel_roles_do_not_leak_operator_candidates(self):
        operator = self.operator_client(); volunteer = Client(); volunteer.force_login(self.profile.user)
        url = f'/api/activities/operations/events/{self.event.pk}/positions/{self.position.pk}/candidates/'
        responses = self.race(lambda: operator.get(url), lambda: volunteer.get(url))
        self.assertEqual([r.status_code for r in responses], [200, 403])
        self.assertNotIn('results', responses[1].json())
        self.assertFalse(Participation.objects.exists())

    def test_parallel_policy_changes_commit_one_revision_and_history(self):
        MatchingPolicy.objects.get_or_create(pk=1)
        clients = [self.operator_client(), self.operator_client()]
        payload = dict(skills_weight=60, experience_weight=15, distance_weight=25, distance_limit_km=50,
            experience_target=5, revision=0, reason='Prueba aislada de configuración concurrente', geocoding_enabled=False)
        responses = self.race(*(lambda c=c: c.put('/api/management/matching-policy/', payload, content_type='application/json') for c in clients))
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        self.assertEqual(MatchingPolicy.objects.get(pk=1).revision, 1)
        self.assertEqual(MatchingPolicyChange.objects.count(), 1)

    def test_parallel_catalog_edits_do_not_silently_overwrite_each_other(self):
        self.operator.user_permissions.add(Permission.objects.get(codename='change_skill'))
        skill = Skill.objects.create(name='Entrada concurrente EVA3')
        clients = [self.operator_client(), self.operator_client()]
        responses = self.race(*(lambda c=c, name=name: c.put('/api/management/catalogs/skills/',
            {'id':skill.pk, 'revision':0, 'name':name, 'is_active':True}, content_type='application/json')
            for c, name in zip(clients, ['Primera edición EVA3', 'Segunda edición EVA3'])))
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        skill.refresh_from_db()
        self.assertEqual(skill.revision, 1)
        self.assertEqual(AuditEvent.objects.filter(action='catalog.updated').count(), 1)

    def test_storage_transfer_does_not_hold_a_database_transaction(self):
        kind = DocumentType.objects.create(name='Transferencia EVA3')
        client = Client(); client.force_login(self.profile.user)
        def store(*args):
            self.assertFalse(connection.in_atomic_block)
            return 'eva3-isolated-file.pdf', 'a'*64
        with patch('documents.views.validate_upload', return_value=(b'fictitious', 'application/pdf', '.pdf', 'clean')), \
                patch('documents.views.save_file', side_effect=store):
            response = client.post('/api/documents/', {'document_type': kind.pk,
                'file': SimpleUploadedFile('fictitious.pdf', b'fictitious', content_type='application/pdf')})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(VolunteerDocument.objects.count(), 1)

    def test_temporary_storage_failure_does_not_block_parallel_matching(self):
        from documents.supabase_storage import StorageUnavailable
        kind = DocumentType.objects.create(name='Fallo externo EVA3')
        volunteer = Client(); volunteer.force_login(self.profile.user)
        operator = self.operator_client()
        with patch('documents.views.validate_upload', return_value=(b'fictitious', 'application/pdf', '.pdf', 'clean')), \
                patch('documents.views.save_file', side_effect=StorageUnavailable()):
            responses = self.race(lambda: volunteer.post('/api/documents/', {'document_type': kind.pk,
                'file': SimpleUploadedFile('fictitious.pdf', b'fictitious', content_type='application/pdf')}),
                lambda: operator.get(f'/api/activities/operations/events/{self.event.pk}/positions/{self.position.pk}/candidates/'))
        self.assertEqual([r.status_code for r in responses], [503, 200])
        self.assertFalse(VolunteerDocument.objects.exists())
        self.assertFalse(Participation.objects.exists())
