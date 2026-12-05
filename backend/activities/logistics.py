"""Transactional changes to published conditions; never replace historical positions."""
from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import AuditEvent
from .models import ContactChange, Event, EventChange, EventPosition, Notification
from .services import Conflict, require_operator


def reconfirm_participants(event, actor):
    """Caller holds the event lock, shared by all participation/contact writes."""
    now = timezone.now()
    participations = list(event.participations.select_for_update(of=('self',)).filter(
        status__in=['applied', 'invited', 'confirmed', 'waitlisted']).select_related('profile'))
    audits, notices = [], []
    for item in participations:
        if item.status in ['invited', 'confirmed']:
            item.status = 'invited'
            item.expires_at = min(now + timedelta(hours=48), event.starts_at)
            item.requires_reconfirmation = True
        item.revision += 1
        item.updated_at = now
        audits.append(AuditEvent(actor=actor, action='participation.conditions.updated', resource=f'participation:{item.pk}'))
        notices.append(Notification(user_id=item.profile.user_id, target='participations', message=(
            f'Cambiaron las condiciones de {event.title}. Revisa horario, ubicación y requisitos. '
            'Las invitaciones y confirmaciones anteriores requieren una nueva aceptación; el cupo no está reservado.')[:300]))
    from .models import Participation, ContactInvitation
    Participation.objects.bulk_update(participations, ['status', 'expires_at', 'requires_reconfirmation', 'revision', 'updated_at'], batch_size=100)
    AuditEvent.objects.bulk_create(audits, batch_size=100)
    # Earlier contact answers cannot authorize acceptance of the new conditions.
    contacts = list(event.contacts.select_for_update().exclude(status__in=['declined', 'cancelled']))
    changes = []
    for contact in contacts:
        previous = contact.status
        contact.status = 'pending_contact'
        contact.expires_at = min(now + timedelta(hours=48), event.starts_at)
        contact.revision += 1
        contact.updated_at = now
        changes.append(ContactChange(contact=contact, actor=actor, from_status=previous, to_status=contact.status,
            action='reopen', note='Nueva ronda por cambio de condiciones; requiere nueva respuesta y confirmación de envío.'))
    ContactInvitation.objects.bulk_update(contacts, ['status', 'expires_at', 'revision', 'updated_at'], batch_size=100)
    ContactChange.objects.bulk_create(changes, batch_size=100)
    if event.request.requester_id:
        notices.append(Notification(user_id=event.request.requester.user_id, target='my-requests',
            message=f'Cambiaron las condiciones de {event.title}. Revisa el detalle de tu solicitud.'[:300]))
    Notification.objects.bulk_create(notices, batch_size=100)


def public_conditions(event):
    # No private address, notes or participant identifiers in public snapshots.
    return {'title': event.title, 'public_description': event.public_description,
            'starts_at': timezone.localtime(event.starts_at).isoformat(), 'ends_at': timezone.localtime(event.ends_at).isoformat(),
            'commune': event.commune, 'is_remote': event.is_remote,
            'positions': [{'id': p.pk, 'name': p.name, 'capacity': p.capacity,
                **{field: sorted(entry.pk for entry in getattr(p, field).all()) for field in
                   ['required_skills', 'desired_skills', 'required_documents', 'required_professions']}}
                for p in event.positions.prefetch_related('required_skills', 'desired_skills', 'required_documents', 'required_professions')]}


@transaction.atomic
def edit_published_logistics(request, event_id, values):
    require_operator(request)
    event = get_object_or_404(Event.objects.select_for_update(), pk=event_id)
    if event.revision != values.pop('revision'):
        raise Conflict()
    if event.status != 'open' or event.starts_at <= timezone.now():
        raise ValidationError('Solo se modifican condiciones de convocatorias abiertas que todavía no comienzan.')
    reason, positions = values.pop('reason'), values.pop('positions')
    existing = {p.pk: p for p in event.positions.prefetch_related('required_skills', 'desired_skills', 'required_documents', 'required_professions')}
    ids = [p['id'] for p in positions if 'id' in p]
    if len(ids) != len(set(ids)) or set(ids) != set(existing):
        raise ValidationError('Conserva todas las funciones existentes y sus identificadores. Puedes agregar funciones; no eliminar su historial.')
    # Avoid ambiguous renames and database uniqueness errors, including name swaps.
    for row in positions:
        if any(p.name.casefold() == row['name'].casefold() and p.pk != row.get('id') for p in existing.values()):
            raise ValidationError('El nombre pertenece a otra función existente. Elige un nombre diferente.')
    before = public_conditions(event)
    old_location = (event.address, event.latitude, event.longitude)
    changed = [field for field, value in values.items() if getattr(event, field) != value]
    for field, value in values.items():
        setattr(event, field, value)
    for row in positions:
        position = existing.get(row.get('id'))
        if position is None:
            position = EventPosition.objects.create(event=event, name=row['name'], capacity=row['capacity'])
        else:
            position.name, position.capacity = row['name'], row['capacity']
            position.save(update_fields=['name', 'capacity'])
        for field in ['required_skills', 'desired_skills', 'required_documents', 'required_professions']:
            if {entry.pk for entry in getattr(position, field).all()} != {entry.pk for entry in row[field]}:
                getattr(position, field).set(row[field])
    after = public_conditions(event)
    if before['positions'] != after['positions']:
        changed.append('positions')
    if not changed:
        raise ValidationError('No hay cambios para guardar.')
    logistical = any(before[field] != after[field] for field in before if field not in ['title', 'public_description']) or old_location != (event.address, event.latitude, event.longitude)
    if not logistical:
        raise ValidationError('Para cambiar solo título, descripción o notas usa Editar información publicada.')
    event.revision += 1
    event.save()
    EventChange.objects.create(event=event, actor=request.user, revision=event.revision, reason=reason,
        fields_changed=changed, before_public=before, after_public=after)
    if logistical:
        reconfirm_participants(event, request.user)
    AuditEvent.objects.create(actor=request.user, action='event.conditions.updated', resource=f'event:{event.pk}')
    return event
