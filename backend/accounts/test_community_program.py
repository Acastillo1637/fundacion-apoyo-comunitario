from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from accounts.models import AuditEvent, User
from activities.models import Event, Notification, Participation, ServiceRequest
from activities.test_participation import authenticate_operator
from volunteers.models import Skill
from volunteers.signals import SKILL_DOCUMENTS


class CommunityProgramTests(TestCase):
    def setUp(self):
        call_command('setup_roles', stdout=StringIO())
        self.actor = User.objects.create_user('planner@example.org')
        self.actor.groups.add(Group.objects.get(name='Administrador general'))
        self.start = (timezone.localdate().replace(day=1) + timedelta(days=32)).replace(day=1)

    def prepare(self, **options):
        call_command('prepare_community_program', start_date=self.start, stdout=StringIO(), **options)

    def test_preview_writes_nothing_and_apply_requires_explicit_authorization(self):
        self.prepare()
        self.assertFalse(Event.objects.exists())
        self.assertFalse(Skill.objects.exists())
        with self.assertRaises(CommandError):
            self.prepare(apply=True, actor=self.actor.pk)
        outsider = User.objects.create_user('outsider@example.org')
        with self.assertRaises(CommandError):
            self.prepare(apply=True, actor=outsider.pk, acknowledge_presentation=True)
        self.assertFalse(ServiceRequest.objects.exists())

    def test_year_program_is_repeat_safe_and_never_creates_contacts_or_fake_evidence(self):
        self.prepare(apply=True, actor=self.actor.pk, acknowledge_presentation=True)
        self.assertEqual(Event.objects.count(), 24)
        months = {(event.starts_at.year, event.starts_at.month) for event in Event.objects.all()}
        self.assertEqual(len(months), 12)
        self.assertEqual(Participation.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)
        self.assertEqual(ServiceRequest.objects.filter(email_verified_at__isnull=False).count(), 0)
        event = Event.objects.first()
        event.title = 'Título editado por coordinación'
        event.status = 'cancelled'
        event.save()
        counts = (AuditEvent.objects.count(), Skill.objects.count(), ServiceRequest.objects.count())
        self.prepare(apply=True, actor=self.actor.pk, acknowledge_presentation=True)
        event.refresh_from_db()
        self.assertEqual(event.title, 'Título editado por coordinación')
        self.assertEqual(event.status, 'cancelled')
        self.assertEqual(Event.objects.count(), 24)
        self.assertEqual(counts, (AuditEvent.objects.count(), Skill.objects.count(), ServiceRequest.objects.count()))
        for skill_name, requirements in SKILL_DOCUMENTS.items():
            skill = Skill.objects.get(name__iexact=skill_name)
            self.assertEqual(set(skill.required_documents.values_list('name', flat=True)), {name for name, _ in requirements})
        for item in Event.objects.select_related('request'):
            self.assertEqual(item.request.description, item.public_description)
            for field in [item.internal_notes, item.public_description, item.request.description, item.request.observations]:
                for marker in ['fictici', 'presentación académica']:
                    self.assertNotIn(marker, field.casefold())
                self.assertNotRegex(field.casefold(), r'\bdemo\b')
        self.assertFalse(Event.objects.filter(title__icontains='demo').exists())
        for item in Event.objects.all():
            self.assertGreaterEqual(timezone.localtime(item.starts_at).date(), self.start)
            self.assertEqual(sum(item.positions.values_list('capacity', flat=True)), 10)
            self.assertIsNone(item.latitude)

    def test_skill_category_is_validated_and_persists_through_api(self):
        authenticate_operator(self.client, self.actor)
        data = {'name': 'Jardinería', 'is_active': True, 'category': 'field'}
        response = self.client.post('/api/management/catalogs/skills/', data, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['category'], 'field')
        data['category'] = 'untrusted'
        self.assertEqual(self.client.post('/api/management/catalogs/skills/', data, content_type='application/json').status_code, 400)
        data['category'] = 'field'
        self.assertEqual(self.client.post('/api/management/catalogs/documents/', data, content_type='application/json').status_code, 400)
