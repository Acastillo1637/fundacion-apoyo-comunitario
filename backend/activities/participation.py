from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Exists, Q, Prefetch, Window, prefetch_related_objects
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import AuditEvent, VolunteerProfile, User
from accounts.portals import is_volunteer
from volunteers.serializers import StrictSerializer
from documents.models import VolunteerDocument
from .models import Event, EventPosition, Notification, Participation
from .services import Conflict, require_operator


def own_profile(request):
    if not is_volunteer(request.user):
        raise PermissionDenied('Esta función pertenece al voluntariado.')
    return get_object_or_404(VolunteerProfile, user=request.user)


def locked_profile(profile_id):
    """After the event lock, consistently lock user before volunteer profile."""
    from accounts.models import User
    identity = get_object_or_404(VolunteerProfile.objects.only('user_id'), pk=profile_id)
    User.objects.select_for_update().get(pk=identity.user_id)
    profile = get_object_or_404(VolunteerProfile.objects.select_for_update(of=('self',)).select_related('user'), pk=profile_id)
    if profile.user_id != identity.user_id:
        raise Conflict()
    return profile


def prepare_eligibility(profiles, positions):
    """Batch read-only matching data. Writes continue to use fresh locked queries."""
    prefetch_related_objects(positions, 'required_skills__required_documents', 'required_documents', 'required_professions__required_documents')
    prefetch_related_objects(profiles, 'user__groups', 'declared_skills', 'declared_professions', Prefetch('documents', queryset=VolunteerDocument.objects.select_related('document_type')),
                             'unavailable_dates', 'availability_slots',
                             Prefetch('participations', queryset=Participation.objects.filter(
                                 status='confirmed', assignment='primary', event__status='open').select_related('event'),
                                      to_attr='matching_confirmed'))


def eligibility(profile, position, prepared=False):
    event = position.event
    reasons = []
    skills = list(position.required_skills.all() if prepared else position.required_skills.prefetch_related('required_documents'))
    professions = list(position.required_professions.all() if prepared else position.required_professions.prefetch_related('required_documents'))
    declared_professions = {entry.profession_id for entry in profile.declared_professions.all()} if professions else set()
    if not {entry.pk for entry in professions}.issubset(declared_professions):
        reasons.append('Faltan profesiones obligatorias para esta función')
    required_docs = list(position.required_documents.all())
    for profession in professions:
        required_docs.extend(profession.required_documents.all())
    inactive = (any(not profession.is_active for profession in professions)
                or any(not skill.is_active for skill in skills)
                or any(not doc.is_active for doc in required_docs)
                or any(not doc.is_active for skill in skills for doc in skill.required_documents.all()))
    if inactive:
        reasons.append('La coordinación debe revisar requisitos desactivados')
    volunteer = any(group.name == 'Voluntario' for group in profile.user.groups.all()) if prepared else profile.user.groups.filter(name='Voluntario').exists()
    if not profile.user.is_active or not volunteer or profile.participation_restricted:
        reasons.append('Participación no habilitada')
    required = {skill.pk for skill in skills}
    declared = {skill.skill_id for skill in profile.declared_skills.all()} if prepared else set(profile.declared_skills.values_list('skill_id', flat=True))
    if not required.issubset(declared):
        reasons.append('Faltan habilidades requeridas')
    documents = {doc.pk for doc in required_docs}
    for skill in skills:
        documents.update(doc.pk for doc in skill.required_documents.all())
    latest_documents = {}
    if documents:
        history = profile.documents.all() if prepared else profile.documents.filter(document_type_id__in=documents).select_related('document_type')
        for document in history:
            previous = latest_documents.get(document.document_type_id)
            if previous is None or previous.version < document.version:
                latest_documents[document.document_type_id] = document
    for document_id in documents:
        latest = latest_documents.get(document_id)
        event_date = timezone.localtime(event.ends_at).date()
        if (not latest or latest.effective_status != 'validated'
                or (latest.expires_on and latest.expires_on < event_date)
                or (not settings.DEBUG and latest.scan_status != 'clean')):
            reasons.append('Falta documentación vigente para la fecha del evento')
            break
    start, end = timezone.localtime(event.starts_at), timezone.localtime(event.ends_at)
    if prepared:
        unavailable = any(day.date == start.date() for day in profile.unavailable_dates.all())
        available = not unavailable and any(slot.weekday == start.weekday() and slot.start_time <= start.time() and slot.end_time >= end.time() for slot in profile.availability_slots.all())
    else:
        unavailable = profile.unavailable_dates.filter(date=start.date())
        available = profile.availability_slots.filter(weekday=start.weekday(), start_time__lte=start.time(), end_time__gte=end.time()).filter(~Exists(unavailable)).exists()
    if start.date() != end.date() or not available:
        reasons.append('Fuera de la disponibilidad declarada')
    overlap = any(item.event_id != event.pk and item.event.starts_at < event.ends_at and item.event.ends_at > event.starts_at for item in profile.matching_confirmed) if prepared else profile.participations.filter(status='confirmed', assignment='primary', event__status='open', event__starts_at__lt=event.ends_at, event__ends_at__gt=event.starts_at).exclude(event=event).exists()
    if overlap:
        reasons.append('Coincide con otra participación confirmada')
    return reasons


def notify(profile, message):
    Notification.objects.create(user=profile.user, message=message[:300], target='participations')


def data(item, operator=False, prepared=False, include_eligibility=True):
    expired = item.status == 'invited' and item.expires_at <= timezone.now()
    result = {'id': str(item.pk), 'event_id': str(item.event_id), 'title': item.event.title, 'public_description': item.event.public_description,
              'position': item.position.name, 'position_id': item.position_id,
              'status': 'expired' if expired else item.status, 'event_status': item.event.status,
              'starts_at': item.event.starts_at, 'ends_at': item.event.ends_at,
              'commune': item.event.commune, 'expires_at': item.expires_at,
              'attendance': item.attendance, 'revision': item.revision, 'assignment': item.assignment,
              'requires_reconfirmation': item.requires_reconfirmation}
    if item.requires_reconfirmation and item.status == 'invited':
        from .services import event_data
        result['current_requirements'] = next(row for row in event_data(item.event)['positions'] if row['id'] == item.position_id)
    if item.status == 'confirmed' and item.assignment == 'primary' and item.event.status != 'cancelled':
        result['address'] = item.event.address
    if operator:
        result.update(name=item.profile.user.get_full_name(), email=item.profile.user.email,
                      profile_id=item.profile_id)
        if include_eligibility:
            result['eligible'] = not eligibility(item.profile, item.position, prepared)
        if item.profile.whatsapp_opt_in_at and item.profile.phone:
            phone = ''.join(character for character in item.profile.phone if character.isdigit())
            if 8 <= len(phone) <= 15:
                assignment = 'como respaldo' if item.assignment == 'backup' else 'como titular'
                text = f'{settings.FOUNDATION_NAME}: tienes una invitación {assignment} para {item.event.title}. Revisa tu espacio en {settings.PUBLIC_APP_URL}/'
                result['whatsapp_url'] = f'https://wa.me/{phone}?{urlencode({"text": text})}'
    return result


class ApplySerializer(StrictSerializer):
    position_id = serializers.IntegerField(min_value=1)


class InviteSerializer(StrictSerializer):
    position_id = serializers.IntegerField(min_value=1)
    profile_id = serializers.IntegerField(min_value=1)
    assignment = serializers.ChoiceField(choices=['primary', 'backup'], default='primary')


class DecisionSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    action = serializers.ChoiceField(choices=['accept', 'decline', 'withdraw', 'confirm', 'reject', 'cancel', 'present', 'absent', 'invite-backup', 'activate-backup'])


def open_event(event):
    if event.status != 'open' or event.starts_at <= timezone.now():
        raise ValidationError('La convocatoria no está abierta o ya comenzó.')


def confirm(item):
    reasons = eligibility(item.profile, item.position)
    if reasons:
        raise ValidationError(' · '.join(reasons))
    taken = Participation.objects.filter(position=item.position, status='confirmed', assignment='primary').exclude(pk=item.pk).count()
    item.status = 'confirmed' if item.assignment == 'backup' or taken < item.position.capacity else 'waitlisted'


@api_view(['GET', 'POST'])
def mine(request):
    profile = own_profile(request)
    if request.method == 'GET':
        from .views import pagination
        rows = profile.participations.select_related('event', 'position')
        page, items = pagination(request, rows)
        return Response({'results': [data(item) for item in items], 'total': rows.count(), 'page': page})
    serializer = ApplySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    identity = get_object_or_404(EventPosition, pk=serializer.validated_data['position_id'])
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=identity.event_id)
        profile = locked_profile(profile.pk)
        position = EventPosition.objects.select_related('event').get(pk=identity.pk)
        open_event(event)
        reasons = eligibility(profile, position)
        if reasons:
            raise ValidationError(' · '.join(reasons))
        item, created = Participation.objects.get_or_create(event=event, profile=profile, defaults={'position': position})
        if not created:
            if item.status == 'invited' and item.expires_at and item.expires_at <= timezone.now():
                item.position = position
                item.status = 'applied'
                item.assignment = 'primary'
                item.expires_at = None
                item.revision += 1
                item.save(update_fields=['position', 'status', 'assignment', 'expires_at', 'revision', 'updated_at'])
            else:
                raise Conflict('Ya existe una postulación o invitación para esta actividad. Revísala en Mis participaciones.')
        AuditEvent.objects.create(actor=request.user, action='participation.applied', resource=f'participation:{item.pk}')
        notify(profile, f'Postulación recibida: {event.title}. El equipo revisará tu participación.')
        secretaries = User.objects.filter(is_active=True, groups__name='Secretaría').distinct()
        Notification.objects.bulk_create([
            Notification(user=secretary, message=f'Nueva postulación de {profile.user.get_full_name()} para la actividad {event.title}.'[:300])
            for secretary in secretaries
        ])
    return Response(data(item), status=201)


@api_view(['GET', 'POST'])
def event_participants(request, event_id):
    require_operator(request)
    event = get_object_or_404(Event, pk=event_id)
    if request.method == 'GET':
        from .views import pagination
        all_rows = event.participations.select_related('profile__user', 'event', 'position')
        rows = all_rows
        assignment = request.query_params.get('assignment', '')
        status = request.query_params.get('status', '')
        compact = request.query_params.get('compact', '0')
        if compact not in ['0', '1'] or assignment not in ['', 'primary', 'backup'] or status not in ['', 'confirmed']:
            raise ValidationError('Filtro de participantes no válido.')
        if assignment:
            rows = rows.filter(assignment=assignment)
        if status:
            rows = rows.filter(status=status)
        page, items = pagination(request, rows)
        items = list(items)
        if compact == '0':
            prepare_eligibility([item.profile for item in items], [item.position for item in items])
        selected = Q()
        if assignment:
            selected &= Q(assignment=assignment)
        if status:
            selected &= Q(status=status)
        totals = all_rows.aggregate(total=Count('pk', filter=selected),
            confirmed=Count('pk', filter=Q(status='confirmed', assignment='primary')),
            backups=Count('pk', filter=Q(status='confirmed', assignment='backup')),
            waiting=Count('pk', filter=Q(status='waitlisted')),
            invited=Count('pk', filter=Q(status='invited', expires_at__gt=timezone.now())))
        positions = list(event.positions.annotate(confirmed=Count('participations', filter=Q(participations__status='confirmed', participations__assignment='primary'))))
        return Response({'results': [data(item, True, prepared=compact == '0', include_eligibility=compact == '0') for item in items],
                         'total': totals.pop('total'), 'page': page,
                         'stats': {**totals, 'capacity': sum(position.capacity for position in positions),
                                   'vacancies': [{'position_id': row.pk, 'name': row.name, 'available': row.capacity - row.confirmed} for row in positions if row.capacity > row.confirmed]}})
    serializer = InviteSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=event.pk)
        profile = locked_profile(values['profile_id'])
        position = get_object_or_404(EventPosition.objects.select_related('event'), pk=values['position_id'], event=event)
        open_event(event)
        reasons = eligibility(profile, position)
        if reasons:
            raise ValidationError(' · '.join(reasons))
        item, created = Participation.objects.get_or_create(event=event, profile=profile, defaults={
            'position': position, 'assignment': values['assignment'], 'status': 'invited', 'expires_at': min(timezone.now() + timedelta(hours=48), event.starts_at)})
        if not created:
            if item.status not in ['declined', 'cancelled', 'rejected'] and not (item.status == 'invited' and item.expires_at <= timezone.now()):
                raise Conflict('Esta persona ya tiene una participación activa para el evento.')
            item.position = position
            item.assignment = values['assignment']
            item.status = 'invited'
            item.expires_at = min(timezone.now() + timedelta(hours=48), event.starts_at)
            item.revision += 1
            item.save(update_fields=['position', 'assignment', 'status', 'expires_at', 'revision', 'updated_at'])
        label = 'respaldo' if item.assignment == 'backup' else 'titular'
        notify(profile, f'Invitación como {label}: {event.title}. Responde antes de {timezone.localtime(item.expires_at):%d/%m %H:%M}.')
        AuditEvent.objects.create(actor=request.user, action='participation.invited', resource=f'participation:{item.pk}')
    return Response(data(item, True), status=201)


@api_view(['GET'])
def candidates(request, event_id, position_id):
    require_operator(request)
    from django.db import connection
    from .matching_snapshot import positions
    rows = positions() if connection.vendor == 'postgresql' else EventPosition.objects.select_related('event')
    position = get_object_or_404(rows, pk=position_id, event_id=event_id)
    if position.event.status in [Event.Status.FINISHED, Event.Status.CANCELLED] or position.event.ends_at <= timezone.now():
        raise Conflict('Esta actividad está cerrada. No se pueden buscar candidatos para eventos finalizados o cancelados.')
    from .matching import ranked_candidates
    return ranked_candidates(request, position)


@api_view(['POST'])
def decision(request, participation_id):
    serializer = DecisionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    action, revision = serializer.validated_data['action'], serializer.validated_data['revision']
    operator = action in ['confirm', 'reject', 'cancel', 'present', 'absent', 'invite-backup', 'activate-backup']
    if operator:
        require_operator(request)
        identity = get_object_or_404(Participation, pk=participation_id)
    else:
        profile = own_profile(request)
        identity = get_object_or_404(Participation, pk=participation_id, profile=profile)
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=identity.event_id)
        profile = locked_profile(identity.profile_id)
        item = Participation.objects.select_for_update(of=('self',)).select_related('event', 'position', 'profile__user').get(pk=identity.pk)
        item.profile = profile
        if item.revision != revision:
            raise Conflict()
        if action in ['present', 'absent']:
            if item.status != 'confirmed' or item.assignment != 'primary' or event.status not in ['open', 'finished'] or event.starts_at > timezone.now():
                raise ValidationError('La asistencia se registra para participantes confirmados desde el inicio del evento.')
            item.attendance = action
        elif action == 'withdraw':
            open_event(event)
            if item.status not in ['applied', 'invited', 'confirmed', 'waitlisted']:
                raise ValidationError('No puedes retirar esta participación.')
            released_slot = item.status == 'confirmed' and item.assignment == 'primary'
            item.status = 'cancelled'
        elif action == 'cancel':
            if item.status not in ['applied', 'invited', 'confirmed', 'waitlisted'] or event.status != 'open':
                raise ValidationError('No se puede cancelar esta participación.')
            item.status = 'cancelled'
        else:
            open_event(event)
            if action in ['invite-backup', 'activate-backup']:
                reasons = eligibility(item.profile, item.position)
                if reasons:
                    raise ValidationError(' · '.join(reasons))
                if action == 'invite-backup':
                    if item.status not in ['applied', 'waitlisted'] or item.assignment != 'primary':
                        raise ValidationError('Selecciona una postulación o lista de espera para proponer un respaldo.')
                    item.assignment = 'backup'
                else:
                    if item.status != 'confirmed' or item.assignment != 'backup':
                        raise ValidationError('Solo se puede activar a un respaldo que haya aceptado.')
                    if Participation.objects.filter(position=item.position, status='confirmed', assignment='primary').count() >= item.position.capacity:
                        raise Conflict('No hay un cupo titular disponible en esta función.')
                    item.assignment = 'primary'
                item.status = 'invited'
                item.expires_at = min(timezone.now() + timedelta(hours=48), event.starts_at)
            elif action in ['accept', 'decline']:
                if item.status != 'invited' or item.expires_at <= timezone.now():
                    raise ValidationError('La invitación ya fue respondida o venció.')
                if action == 'accept':
                    confirm(item)
                else:
                    item.status = 'declined'
            elif action in ['confirm', 'reject']:
                if item.status not in ['applied', 'waitlisted']:
                    raise ValidationError('La decisión requiere una postulación o lista de espera.')
                if action == 'confirm':
                    confirm(item)
                else:
                    item.status = 'rejected'
        if item.status != 'invited':
            item.requires_reconfirmation = False
        item.revision += 1
        item.save(update_fields=['status', 'assignment', 'expires_at', 'attendance', 'revision', 'updated_at', 'requires_reconfirmation'])
        if action in ['invite-backup', 'activate-backup']:
            assignment = 'respaldo' if item.assignment == 'backup' else 'titular'
            notify(item.profile, f'{event.title}: recibiste una invitación como {assignment}. Revisa las condiciones y acepta o rechaza desde tu espacio.')
        else:
            assignment = 'respaldo' if item.assignment == 'backup' else 'titular'
            notify(item.profile, f'{event.title}: participación como {assignment} actualizada ({item.status}).')
        if action == 'withdraw':
            secretaries = User.objects.filter(
                is_active=True,
                groups__name='Secretaría'
            ).distinct()

            message = (
                f'{profile.user.get_full_name()} ha cancelado su '
                f'participación en la actividad {event.title}.'
            )

            if released_slot:
                message += ' Se ha liberado un cupo titular.'

            Notification.objects.bulk_create([
                Notification(
                    user=secretary,
                    message=message[:300]
                )
                for secretary in secretaries
            ])

        AuditEvent.objects.create(actor=request.user, action=f'participation.{action}', resource=f'participation:{item.pk}')
    return Response(data(item, operator))


class NotificationReadSerializer(StrictSerializer):
    read_all = serializers.BooleanField(required=False)
    read_id = serializers.IntegerField(min_value=1, required=False)

    def validate(self, values):
        if not (set(values) == {'read_id'} or values == {'read_all': True}):
            raise ValidationError('Indica una notificación o marca todas como leídas.')
        return values


@api_view(['GET', 'POST'])
def notifications(request):
    try:
        page = int(request.query_params.get('page', 1))
        if not 1 <= page <= 100000:
            raise ValueError()
    except ValueError:
        raise ValidationError('Página no válida.')
    unread_only = request.query_params.get('unread_only', '0')
    if unread_only not in ['0', '1']:
        raise ValidationError('Filtro de lectura no válido.')
    if request.method == 'POST':
        serializer = NotificationReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get('read_all'):
            request.user.notifications.filter(read_at__isnull=True).update(read_at=timezone.now())
        else:
            item = get_object_or_404(request.user.notifications, pk=serializer.validated_data['read_id'])
            request.user.notifications.filter(pk=item.pk, read_at__isnull=True).update(read_at=timezone.now())
    rows = request.user.notifications.all()
    if unread_only == '1':
        rows = rows.filter(read_at__isnull=True)
    # The window counts every unread notification before LIMIT, in the same
    # round trip as the latest 30 rows (including when older rows are unread).
    results = list(rows.annotate(unread_total=Window(Count('pk', filter=Q(read_at__isnull=True))),
                                 result_total=Window(Count('pk')))[(page-1)*30:page*30].values(
        'id', 'message', 'target', 'read_at', 'created_at', 'unread_total', 'result_total'))
    totals = results[0] if results else (rows.aggregate(unread_total=Count('pk', filter=Q(read_at__isnull=True)),
                                                     result_total=Count('pk')) if page > 1 else {'unread_total': 0, 'result_total': 0})
    unread, total = totals['unread_total'], totals['result_total']
    for item in results:
        item.pop('unread_total')
        item.pop('result_total')
    return Response({'unread': unread, 'results': results, 'page': page, 'page_size': 30, 'total': total})


@api_view(['GET'])
def participation_status(request):
    profile = own_profile(request)
    return Response({'restricted': profile.participation_restricted,
                     'reason': profile.restriction_reason if profile.participation_restricted else '',
                     'expires_at': profile.restriction_expires_at if profile.participation_restricted else None})
