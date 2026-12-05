"""Fixture/integrity helper, admitted only in the disposable EVA3 database."""
import json
import os
import sys
import uuid
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db.models import Count, F, Q
from django.utils import timezone
from accounts.models import RateBucket, RequesterProfile, User, VolunteerProfile
from activities.models import ContactInvitation, Event, EventPosition, MatchingPolicy, Participation, ServiceRequest
from volunteers.models import AvailabilitySlot


def guard():
    db = settings.DATABASES['default']
    if not (settings.DEBUG and db['HOST'] == '127.0.0.1' and db['NAME'] == 'eva3_isolated'
            and os.environ.get('EVA3_ISOLATED_TOKEN') and settings.FOUNDATION_NAME == 'EVA3 ensayo aislado'):
        raise SystemExit('Solo se permiten los datos del entorno efímero EVA3.')


def seed(destination):
    call_command('setup_roles', verbosity=0)
    now = timezone.now()
    start = (timezone.localtime() + timedelta(days=14)).replace(hour=10, minute=0, second=0, microsecond=0)
    source = ServiceRequest.objects.create(submission_id=uuid.uuid4(), requester_type='person', contact_name='Fixture EVA3',
        email='fixture@example.org', phone='+56912345678', description='Solicitud aislada y ficticia para EVA3',
        quantity=1, starts_at=start, ends_at=start+timedelta(hours=2), address='Ubicación ficticia', commune='Santiago',
        privacy_accepted_at=now, status='approved', email_verified_at=now)
    event = Event.objects.create(request=source, title='Convocatoria aislada EVA3', public_description='Actividad ficticia de carga y concurrencia.',
        starts_at=source.starts_at, ends_at=source.ends_at, address=source.address, commune='Santiago',
        latitude=-33.45, longitude=-70.66, status='open')
    position = EventPosition.objects.create(event=event, name='Apoyo ficticio', capacity=1)
    password = os.environ['EVA3_ISOLATED_TOKEN']
    password_hash = make_password(password)
    accounts = []
    roles = [('volunteer', 'Voluntario'), ('requester', 'Solicitante'), ('secretary', 'Secretaría'), ('admin', 'Administrador general')]
    for index in range(100):
        role, group = roles[index % 4]
        user = User.objects.create(email=f'eva3-{index}@example.org', first_name='Persona ficticia', last_name=str(index),
            password=password_hash, is_staff=role == 'admin')
        user.groups.add(Group.objects.get(name=group))
        row = {'email': user.email, 'role': role}
        if role == 'volunteer':
            profile = VolunteerProfile.objects.create(user=user, adult_confirmed_at=now, privacy_accepted_at=now,
                whatsapp_opt_in_at=now, phone='+56912345678', commune='Santiago', reference_latitude=-33.46, reference_longitude=-70.65)
            AvailabilitySlot.objects.create(profile=profile, weekday=start.weekday(), start_time=start.time(), end_time=(start+timedelta(hours=2)).time())
            row['profile_id'] = profile.pk
        elif role == 'requester':
            RequesterProfile.objects.create(user=user, requester_type='person', phone='+56912345678', commune='Santiago',
                adult_confirmed_at=now, privacy_accepted_at=now)
        accounts.append(row)
    MatchingPolicy.objects.get_or_create(pk=1)
    payload = {'accounts': accounts, 'password': password, 'event_id': str(event.pk), 'position_id': position.pk,
        'date': str(start.date()), 'start_time': '10:00', 'end_time': '12:00'}
    Path(destination).write_text(json.dumps(payload), encoding='utf-8')


def integrity(destination):
    def duplicates(model, fields):
        return model.objects.values(*fields).annotate(n=Count('pk')).filter(n__gt=1).count()
    result = {'duplicate_emails': duplicates(User, ['email']),
        'duplicate_participations': duplicates(Participation, ['event_id', 'profile_id']),
        'duplicate_contacts': duplicates(ContactInvitation, ['event_id', 'profile_id']),
        'duplicate_submissions': duplicates(ServiceRequest, ['submission_id']),
        'overassigned_positions': EventPosition.objects.annotate(taken=Count('participations',
            filter=Q(participations__status='confirmed', participations__assignment='primary'))).filter(taken__gt=F('capacity')).count(),
        'participations': Participation.objects.count(), 'confirmed': Participation.objects.filter(status='confirmed', assignment='primary').count(),
        'contacts': ContactInvitation.objects.count(), 'requests': ServiceRequest.objects.count()}
    Path(destination).write_text(json.dumps(result, indent=2), encoding='utf-8')
    if any(result[key] for key in result if key.startswith('duplicate_') or key == 'overassigned_positions'):
        raise SystemExit('Se detectó una inconsistencia en la carga aislada.')


def reset_budgets(destination):
    # Only this fixture's guarded disposable database; never a shared database.
    RateBucket.objects.all().delete()


if __name__ == '__main__':
    guard()
    {'seed': seed, 'integrity': integrity, 'reset-budgets': reset_budgets}[sys.argv[1]](sys.argv[2])
