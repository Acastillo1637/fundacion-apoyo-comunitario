import hashlib
import json
from uuid import UUID

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.core import signing
from django.core.mail import send_mail
from django.db import IntegrityError, transaction, models
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from accounts.models import AuditEvent
from accounts.security import portal_authenticated
from .models import Event, EventChange, EventPosition, EventTransition, RequestTransition, ServiceRequest, Notification


class Conflict(APIException):
    status_code = 409
    default_detail = 'La información cambió en otra sesión. Recarga antes de continuar.'


class CreationEncoder(DjangoJSONEncoder):
    def default(self, value):
        if isinstance(value, models.Model):
            return {'model': value._meta.label_lower, 'pk': str(value.pk)}
        return super().default(value)


def require_operator(request):
    if not request.user.has_perm('activities.manage_operations') or not portal_authenticated(request):
        raise PermissionDenied('La operación requiere permiso de gestión de actividades y una sesión vigente.')


def schedule_data(item):
    start = timezone.localtime(item.starts_at)
    end = timezone.localtime(item.ends_at)
    return {'date': start.date(), 'start_time': start.strftime('%H:%M'), 'end_time': end.strftime('%H:%M'), 'timezone': settings.TIME_ZONE}


def request_data(item, detail=False):
    data = {
        'id': str(item.pk), 'requester_type': item.requester_type, 'contact_name': item.contact_name,
        'organization': item.organization, 'quantity': item.quantity, 'commune': item.commune,
        'status': item.status, 'revision': item.revision,
        'email_verified': item.email_verified_at is not None, 'from_account': bool(item.requester_id), 'created_at': item.created_at,
        **schedule_data(item),
    }
    if detail:
        data.update(email=item.email, phone=item.phone, description=item.description,
                    address=item.address, observations=item.observations,
                    skills=[{'id': skill.pk, 'name': skill.name} for skill in item.skills.all()],
                    events=[{'id': str(event.pk), 'title': event.title, 'status': event.status} for event in item.events.all()],
                    history=[{'from': change.from_status, 'to': change.to_status, 'reason': change.reason, 'at': change.created_at} for change in item.transitions.all()])
    return data


def event_data(item, private=False):
    from django.db.models import prefetch_related_objects
    positions = list(item.positions.all())
    prefetch_related_objects(positions, 'required_skills__required_documents', 'required_documents', 'desired_skills', 'required_professions__required_documents')
    data = {
        'id': str(item.pk), 'title': item.title, 'public_description': item.public_description,
        'commune': item.commune, 'status': item.status, **schedule_data(item),
        'capacity': sum(position.capacity for position in positions), 'is_remote':item.is_remote,
        'starts_at': item.starts_at, 'ends_at': item.ends_at,
        'positions': [
            {'id': position.pk, 'name': position.name, 'capacity': position.capacity,
             'required_professions': [{'id': profession.pk, 'name': profession.name} for profession in position.required_professions.all()],
             'required_skills': [{'id': skill.pk, 'name': skill.name} for skill in position.required_skills.all()],
             'required_documents': [{'id': document.pk, 'name': document.name} for document in position.required_documents.all()],
             'desired_skills': [{'id': skill.pk, 'name': skill.name} for skill in position.desired_skills.all()],
             'inherited_documents': list({document.pk: {'id': document.pk, 'name': document.name}
                                          for requirement in [*position.required_skills.all(), *position.required_professions.all()] for document in requirement.required_documents.all()}.values())}
            for position in positions
        ],
    }
    if private:
        data['location'] = {'latitude':item.latitude, 'longitude':item.longitude, 'is_remote':item.is_remote}
        data.update(request_id=str(item.request_id), address=item.address, internal_notes=item.internal_notes,
                    revision=item.revision,
                    can_edit_information=item.status == 'open' and item.starts_at > timezone.now(),
                    changes=[{'revision': change.revision, 'reason': change.reason, 'fields_changed': change.fields_changed,
                              'at': change.created_at, 'actor': change.actor.get_full_name() or 'Coordinación'}
                             for change in (item.loaded_changes if hasattr(item, 'loaded_changes') else item.changes.select_related('actor').all()[:20])],
                    history=[{'from': change.from_status, 'to': change.to_status, 'reason': change.reason, 'at': change.created_at} for change in item.transitions.all()])
    return data


def event_card(item):
    """List cards need no private histories or per-position requirements."""
    return {'id': str(item.pk), 'title': item.title, 'public_description': item.public_description,
            'commune': item.commune, 'status': item.status, 'revision': item.revision,
            'starts_at': item.starts_at, 'ends_at': item.ends_at,
            'capacity': item.total_capacity or 0, **schedule_data(item)}


def send_verification(item):
    token = signing.dumps({'id': str(item.pk), 'nonce': str(item.verification_nonce)}, salt='service-request-email')
    url = f'{settings.PUBLIC_APP_URL.rstrip("/")}/#confirm-request={token}'
    send_mail(
        f'{settings.FOUNDATION_NAME}: confirma tu solicitud',
        f'Confirma tu correo para que la fundación pueda evaluar la solicitud.\n\n{url}\n\n'
        'El enlace vence en 48 horas. No confirma la aprobación de la actividad.\n'
        'Si no realizaste esta solicitud, puedes ignorar el mensaje.',
        settings.DEFAULT_FROM_EMAIL, [item.email], fail_silently=False,
    )


def replace_positions(event, positions):
    event.positions.all().delete()
    for data in positions:
        position = EventPosition.objects.create(event=event, name=data['name'], capacity=data['capacity'])
        position.required_professions.set(data.get('required_professions', []))
        position.required_skills.set(data['required_skills'])
        position.required_documents.set(data['required_documents'])
        position.desired_skills.set(data.get('desired_skills', []))


@transaction.atomic
def transition_request(request, request_id, data):
    require_operator(request)
    item = get_object_or_404(ServiceRequest.objects.select_for_update(), pk=request_id)
    if item.revision != data['revision']:
        raise Conflict()
    allowed = {'pending': ['in_review'], 'in_review': ['approved', 'rejected']}
    target = data['status']
    if target not in allowed.get(item.status, []):
        raise ValidationError('Transición de solicitud no permitida.')
    if target == 'approved' and not item.email_verified_at and not item.requester_id:
        raise ValidationError('El solicitante debe verificar su correo antes de aprobar.')
    if target == 'approved' and item.starts_at <= timezone.now():
        raise ValidationError('La fecha solicitada ya pasó. Coordina una nueva solicitud con fecha vigente.')
    if target == 'rejected' and not data['reason'].strip():
        raise ValidationError('Debes justificar el rechazo.')
    RequestTransition.objects.create(request=item, actor=request.user, from_status=item.status, to_status=target, reason=data['reason'])
    item.status = target
    item.revision += 1
    item.save(update_fields=['status', 'revision'])
    AuditEvent.objects.create(actor=request.user, action=f'request.{target}', resource=f'request:{item.pk}')
    if item.requester_id:
        Notification.objects.create(user=item.requester.user, target='my-requests', message=f'Solicitud actualizada: {item.get_status_display()}. Revisa Mis solicitudes.')
    return item


@transaction.atomic
def create_event(request, request_id, data):
    require_operator(request)
    source = get_object_or_404(ServiceRequest.objects.select_for_update(), pk=request_id)
    key = request.headers.get('Idempotency-Key')
    fingerprint = ''
    if key:
        try:
            key = UUID(key)
        except (ValueError, AttributeError):
            raise ValidationError('Idempotency-Key debe ser un UUID válido.')
        fingerprint = hashlib.sha256(json.dumps([str(request.user.pk), str(request_id), data],
            cls=CreationEncoder, sort_keys=True).encode()).hexdigest()
        previous = Event.objects.filter(creation_key=key).first()
        if previous:
            if previous.creation_fingerprint != fingerprint:
                raise Conflict('La clave de envío ya se utilizó con otros datos. Revisa el evento creado.')
            return previous
    if source.status != 'approved' or (not source.email_verified_at and not source.requester_id):
        raise ValidationError('Solo una solicitud aprobada y verificada puede generar eventos.')
    positions = data.pop('positions')
    try:
        with transaction.atomic():
            item = Event.objects.create(request=source, creation_key=key,
                creation_fingerprint=fingerprint, **data)
    except IntegrityError:
        # Different source requests do not share the source lock. A unique
        # creation key still prevents duplication across them.
        if key and Event.objects.filter(creation_key=key).exists():
            raise Conflict('La clave de envío ya se utilizó. Revisa las convocatorias antes de repetir.')
        raise
    replace_positions(item, positions)
    AuditEvent.objects.create(actor=request.user, action='event.created', resource=f'event:{item.pk}')
    return item


@transaction.atomic
def update_published_event(request, event_id, data):
    require_operator(request)
    item = get_object_or_404(Event.objects.select_for_update(of=('self',)).select_related('request__requester__user'), pk=event_id)
    if item.revision != data['revision']:
        raise Conflict()
    if item.status != 'open' or item.starts_at <= timezone.now():
        raise ValidationError('Solo se actualiza información de convocatorias abiertas que todavía no comienzan.')
    changed = [field for field in ['title', 'public_description', 'internal_notes'] if field in data and getattr(item, field) != data[field]]
    if not changed:
        raise ValidationError('No hay cambios para guardar.')
    public_fields = [field for field in changed if field != 'internal_notes']
    before = {field: getattr(item, field) for field in public_fields}
    for field in changed:
        setattr(item, field, data[field])
    item.revision += 1
    item.save(update_fields=[*changed, 'revision'])
    EventChange.objects.create(event=item, actor=request.user, revision=item.revision, reason=data['reason'],
        fields_changed=changed, before_public=before, after_public={field: getattr(item, field) for field in public_fields})
    if public_fields:
        audience = models.Q(status__in=['applied', 'confirmed', 'waitlisted']) | models.Q(status='invited', expires_at__gt=timezone.now())
        recipients = {user_id: 'participations' for user_id in item.participations.filter(
            audience, profile__user__is_active=True).values_list('profile__user_id', flat=True)}
        if item.request.requester_id and item.request.requester.user.is_active:
            recipients.setdefault(item.request.requester.user_id, 'my-requests')
        Notification.objects.bulk_create([Notification(user_id=user_id, target=target,
            message=f'Se actualizó la información pública de {item.title}. Revisa el título y la descripción de la convocatoria.')
            for user_id, target in recipients.items()])
    AuditEvent.objects.create(actor=request.user, action='event.information.updated', resource=f'event:{item.pk}')
    return item


@transaction.atomic
def edit_event(request, event_id, data):
    require_operator(request)
    item = get_object_or_404(Event.objects.select_for_update(), pk=event_id)
    if item.revision != data.pop('revision'):
        raise Conflict()
    if item.status != 'draft':
        raise ValidationError('Solo se pueden editar borradores. Los cambios de actividades publicadas requieren el flujo de comunicación que se incorporará después.')
    positions = data.pop('positions')
    for field, value in data.items():
        setattr(item, field, value)
    item.revision += 1
    item.save()
    replace_positions(item, positions)
    AuditEvent.objects.create(actor=request.user, action='event.updated', resource=f'event:{item.pk}')
    return item


@transaction.atomic
def transition_event(request, event_id, data):
    require_operator(request)
    item = get_object_or_404(Event.objects.select_for_update(), pk=event_id)
    if item.revision != data['revision']:
        raise Conflict()
    target = data['status']
    allowed = {'draft': ['open', 'cancelled'], 'open': ['finished', 'cancelled']}
    if target not in allowed.get(item.status, []):
        raise ValidationError('Transición de evento no permitida.')
    if target == 'open':
        if item.starts_at <= timezone.now() or not item.positions.exists():
            raise ValidationError('El evento debe ser futuro y tener funciones con cupos.')
        for position in item.positions.all():
            if position.required_professions.filter(is_active=False).exists() or position.required_professions.filter(required_documents__is_active=False).exists() or position.required_skills.filter(is_active=False).exists() or position.required_documents.filter(is_active=False).exists() or position.required_skills.filter(required_documents__is_active=False).exists():
                raise ValidationError('Revisa los requisitos desactivados antes de publicar.')
    if target == 'finished' and item.ends_at > timezone.now():
        raise ValidationError('No se puede finalizar una actividad que aún no termina.')
    if target == 'cancelled' and not data['reason'].strip():
        raise ValidationError('Debes registrar el motivo de cancelación.')
    EventTransition.objects.create(event=item, actor=request.user, from_status=item.status, to_status=target, reason=data['reason'])
    item.status = target
    item.revision += 1
    item.save(update_fields=['status', 'revision'])
    AuditEvent.objects.create(actor=request.user, action=f'event.{target}', resource=f'event:{item.pk}')
    if target == 'cancelled':
        for participation in item.participations.filter(status__in=['applied', 'invited', 'confirmed', 'waitlisted']).select_related('profile'):
            Notification.objects.create(user_id=participation.profile.user_id, target='participations', message=f'Actividad cancelada: {item.title}.')
        item.participations.filter(status__in=['applied', 'invited', 'confirmed', 'waitlisted']).update(status='cancelled', revision=models.F('revision') + 1)
    return item


def finalize_expired_events():
    # Most reads have nothing to close. Avoid BEGIN/COMMIT over the remote
    # connection in that case; the locked query below still rechecks the state.
    if not Event.objects.filter(status=Event.Status.OPEN, ends_at__lte=timezone.now()).exists():
        return
    with transaction.atomic():
        _finalize_expired_events_locked()


def _finalize_expired_events_locked():
    # Independent requests must not wait for events another worker is already
    # processing. SQLite's no-op locks remain only a development fallback.
    from django.db import connection
    lock_options = {'skip_locked': True} if connection.features.has_select_for_update_skip_locked else {}
    expired_events = list(Event.objects.select_for_update(**lock_options).filter(
        status=Event.Status.OPEN,
        ends_at__lte=timezone.now()
    ).order_by('pk')[:100])
    if not expired_events:
        return
    EventTransition.objects.bulk_create([EventTransition(
        event=item, actor=None, from_status=item.status,
        to_status=Event.Status.FINISHED,
        reason='Finalización automática por término de la actividad.'
    ) for item in expired_events])
    for item in expired_events:
        item.status = Event.Status.FINISHED
        item.revision += 1
    Event.objects.bulk_update(expired_events, ['status', 'revision'])
    AuditEvent.objects.bulk_create([AuditEvent(
        actor=None, action='event.finished.automatic', resource=f'event:{item.pk}'
    ) for item in expired_events])
