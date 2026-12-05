from datetime import timedelta
from unittest.mock import patch
from types import SimpleNamespace

from django.contrib.auth.models import Permission
from django.db import connection
from django.test import Client, TestCase
from django.utils import timezone

from accounts.models import AuditEvent, User
from documents.models import VolunteerDocument
from volunteers.models import Profession, VolunteerProfession
from volunteers.tests import make_profile
from .models import ContactChange, ContactInvitation, EventChange, EventPosition, Participation
from .participation import eligibility
from .services import event_data
from .test_participation import authenticate_operator, available, event_fixture


class PublishedConditionsTests(TestCase):
    def setUp(self):
        self.event, self.position = event_fixture()
        self.profile = make_profile('conditions@example.org')
        available(self.profile, self.event)
        self.item = Participation.objects.create(event=self.event, position=self.position, profile=self.profile, status='confirmed')
        self.operator = User.objects.create_user('conditions-operator@example.org')
        self.operator.user_permissions.add(Permission.objects.get(codename='manage_operations'))
        self.staff = Client()
        authenticate_operator(self.staff, self.operator)
        self.client.force_login(self.profile.user)
        self.url = f'/api/activities/operations/events/{self.event.pk}/logistics/'

    def payload(self):
        detail = event_data(self.event, private=True)
        return {field: detail[field] for field in ['title', 'public_description', 'date', 'start_time', 'end_time', 'address', 'commune', 'internal_notes', 'revision']} | {
            'reason': 'Cambio de condiciones para coordinación.', **detail['location'],
            'positions': [{'id': self.position.pk, 'name': self.position.name, 'capacity': 2,
                'required_skills': [], 'desired_skills': [], 'required_documents': [], 'required_professions': []}]}

    def update(self, payload=None):
        return self.staff.put(self.url, payload or self.payload(), content_type='application/json')

    def respond(self, revision):
        return self.client.post(f'/api/activities/participations/{self.item.pk}/decision/',
            {'revision': revision, 'action': 'accept'}, content_type='application/json')

    def test_edit_preserves_identity_releases_cupo_and_requires_fresh_acceptance(self):
        contact = ContactInvitation.objects.create(event=self.event, position=self.position, profile=self.profile, status='accepted')
        ContactChange.objects.create(contact=contact, actor=self.operator, action='sent', from_status='contact_started', to_status='sent')
        result = self.update()
        self.assertEqual(result.status_code, 200, result.content)
        self.item.refresh_from_db()
        self.assertEqual(self.item.position_id, self.position.pk)
        self.assertEqual(self.item.status, 'invited')
        self.assertTrue(self.item.requires_reconfirmation)
        self.assertEqual(Participation.objects.filter(status='confirmed').count(), 0)
        self.assertEqual(self.respond(0).status_code, 409)
        fresh = self.client.get('/api/activities/participations/').json()['results'][0]
        self.assertTrue(fresh['requires_reconfirmation'])
        self.assertEqual(fresh['current_requirements']['capacity'], 2)
        self.assertEqual(self.respond(fresh['revision']).status_code, 200)
        self.item.refresh_from_db()
        self.assertFalse(self.item.requires_reconfirmation)
        self.assertEqual(self.item.status, 'confirmed')
        contact.refresh_from_db()
        self.assertEqual(contact.status, 'pending_contact')
        from .contacts import delivery_data
        self.assertFalse(delivery_data(contact)['send_confirmed'])
        self.assertEqual(EventChange.objects.get().actor, self.operator)
        self.assertTrue(AuditEvent.objects.filter(action='participation.conditions.updated').exists())

    def test_new_requirements_block_reconfirmation(self):
        profession = Profession.objects.create(name='Profesión obligatoria de prueba')
        payload = self.payload()
        payload['positions'][0]['required_professions'] = [profession.pk]
        self.assertEqual(self.update(payload).status_code, 200)
        self.assertEqual(self.respond(1).status_code, 400)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, 'invited')

    def test_rescheduling_rechecks_availability_and_preserves_backups(self):
        self.item.assignment = 'backup'
        self.item.save(update_fields=['assignment'])
        payload = self.payload() | {'start_time': '15:00', 'end_time': '16:00'}
        self.assertEqual(self.update(payload).status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.assignment, 'backup')
        self.assertTrue(self.item.requires_reconfirmation)
        self.assertEqual(self.respond(1).status_code, 400)

    def test_rejects_duplicate_or_inactive_professions_without_partial_changes(self):
        profession = Profession.objects.create(name='Profesión desactivada', is_active=False)
        for ids in [[profession.pk], [profession.pk, profession.pk]]:
            payload = self.payload()
            payload['positions'][0]['required_professions'] = ids
            self.assertEqual(self.update(payload).status_code, 400)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, 'confirmed')
        self.assertFalse(EventChange.objects.exists())

    def test_information_only_changes_use_separate_flow_and_roll_back(self):
        payload = self.payload()
        payload['positions'][0]['capacity'] = self.position.capacity
        payload['title'] = 'Solo cambia el título público'
        self.assertEqual(self.update(payload).status_code, 400)
        self.event.refresh_from_db()
        self.assertNotEqual(self.event.title, payload['title'])
        self.assertFalse(EventChange.objects.exists())

    def test_capacity_reduction_waitlists_second_acceptance(self):
        other = make_profile('conditions-other@example.org')
        available(other, self.event)
        second = Participation.objects.create(event=self.event, position=self.position, profile=other, status='confirmed')
        payload = self.payload()
        payload['positions'][0]['name'] = 'Nueva función de apoyo'
        payload['positions'][0]['capacity'] = 1
        self.assertEqual(self.update(payload).status_code, 200)
        self.assertEqual(self.respond(1).status_code, 200)
        self.client.force_login(other.user)
        response = self.client.post(f'/api/activities/participations/{second.pk}/decision/', {'revision': 1, 'action': 'accept'}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        second.refresh_from_db()
        self.assertEqual(second.status, 'waitlisted')

    def test_rejects_stale_revision_removed_or_foreign_positions_and_authority_fields(self):
        for change in [{'revision': 9}, {'positions': []}, {'status': 'finished'},
                       {'positions': [self.payload()['positions'][0] | {'id': self.position.pk + 1000}]}]:
            response = self.update(self.payload() | change)
            self.assertIn(response.status_code, [400, 409])
        self.assertFalse(EventChange.objects.exists())
        self.assertEqual(self.event.positions.count(), 1)

    def test_permissions_and_started_event(self):
        self.assertEqual(self.client.put(self.url, self.payload(), content_type='application/json').status_code, 403)
        self.event.starts_at = timezone.now() - timedelta(hours=1)
        self.event.save(update_fields=['starts_at'])
        self.assertEqual(self.update().status_code, 400)

    def test_existing_location_endpoint_also_requires_reconfirmation(self):
        response = self.staff.put(self.url.replace('logistics/', 'location/'), {
            'latitude': -33.44, 'longitude': -70.66, 'address': 'Nuevo lugar público', 'commune': 'Santiago',
            'is_remote': False, 'revision': 0, 'reason': 'Cambio del lugar de encuentro.'}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.item.refresh_from_db()
        self.assertTrue(self.item.requires_reconfirmation)
        self.assertEqual(self.item.status, 'invited')


class RequiredProfessionTests(TestCase):
    def setUp(self):
        self.event, self.position = event_fixture()
        self.profile = make_profile('profession-match@example.org')
        available(self.profile, self.event)
        self.profession = Profession.objects.create(name='Profesión para matching')
        self.position.required_professions.add(self.profession)

    def test_profession_and_its_approved_valid_documents_are_required(self):
        self.assertIn('Faltan profesiones obligatorias para esta función', eligibility(self.profile, self.position))
        VolunteerProfession.objects.create(profile=self.profile, profession=self.profession)
        self.assertTrue(eligibility(self.profile, self.position))
        for document_type in self.profession.required_documents.all():
            VolunteerDocument.objects.create(profile=self.profile, document_type=document_type, version=1, storage_key='profession-title',
                size=1, mime_type='application/pdf', checksum='a'*64, scan_status='clean', status='validated',
                expires_on=timezone.localdate() + timedelta(days=90))
        self.assertEqual(eligibility(self.profile, self.position), [])
        self.profile.documents.update(expires_on=timezone.localdate())
        self.assertTrue(eligibility(self.profile, self.position))

    def test_postgresql_snapshot_and_portable_matching_agree_for_professions(self):
        if connection.vendor != 'postgresql':
            self.skipTest('PostgreSQL snapshot')
        from rest_framework.request import Request
        from rest_framework.test import APIRequestFactory
        from .matching import ranked_candidates
        from .matching_snapshot import positions
        request = Request(APIRequestFactory().get('/', {'eligible_only': '0'}))
        def compare():
            with self.assertNumQueries(4):
                optimized = ranked_candidates(request, positions().get(pk=self.position.pk)).data
            with patch('activities.matching.connection', SimpleNamespace(vendor='sqlite')):
                portable = ranked_candidates(request, EventPosition.objects.select_related('event').get(pk=self.position.pk)).data
            self.assertEqual(optimized, portable)
        compare()
        VolunteerProfession.objects.create(profile=self.profile, profession=self.profession)
        compare()
        for document_type in self.profession.required_documents.all():
            VolunteerDocument.objects.create(profile=self.profile, document_type=document_type, version=1, storage_key='snapshot-title',
                size=1, mime_type='application/pdf', checksum='a'*64, scan_status='clean', status='validated')
        compare()
        self.profession.is_active = False
        self.profession.save()
        compare()
