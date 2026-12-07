from datetime import datetime, time
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from activities.models import Event, Notification, Participation, ServiceRequest
from activities.services import Conflict, require_operator
from documents.models import VolunteerDocument
from volunteers.models import DocumentType, Profession, Skill
from volunteers.serializers import StrictSerializer
from .models import AccountChange, AuditEvent, User, VolunteerProfile
from .portals import can_access_portal
from .security import portal_authenticated
from .phones import ChileanMobileField
from .communes import validate_commune


def audit_actor_name(entry):
    if entry.actor is not None:
        return entry.actor.get_full_name() or 'Cuenta autenticada'
    if entry.action in {'request.created', 'request.email_verified'}:
        return 'Portal público'
    return 'Sistema'


class AccountProfileSerializer(StrictSerializer):
    first_name = serializers.CharField(max_length=80)
    last_name = serializers.CharField(max_length=80)
    revision = serializers.IntegerField(min_value=0)
    phone = ChileanMobileField(required=True, allow_blank=False)
    commune = serializers.CharField(max_length=80, required=False)
    address = serializers.CharField(max_length=200, required=False, allow_blank=True)

    def validate_commune(self, value):
        return validate_commune(value)


def own_account_data(user, include_access=True):
    from .views import user_data
    # Contact/address are returned only by this owner-scoped endpoint, never
    # added to login/session payloads or general user listings.
    identity = user_data(user) if include_access else {
        'id': str(user.pk), 'first_name': user.first_name, 'last_name': user.last_name,
        'email': user.email, 'management_revision': user.management_revision}
    return {**identity, 'contact': {'phone': user.contact_phone,
        'commune': user.contact_commune, 'address': user.contact_address}}


@api_view(['GET', 'PATCH'])
def account_profile(request):
    if request.method == 'GET':
        return Response(own_account_data(request.user, include_access=False))
    serializer = AccountProfileSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if user.management_revision != values['revision']:
            from activities.services import Conflict
            raise Conflict()
        user.first_name, user.last_name = values['first_name'], values['last_name']
        contact_fields = []
        for field in ['phone', 'commune', 'address']:
            if field in values:
                setattr(user, 'contact_' + field, values[field])
                contact_fields.append('contact_' + field)
        user.management_revision += 1
        user.save(update_fields=['first_name', 'last_name', 'management_revision', *contact_fields])
        AuditEvent.objects.create(actor=user, action='account.profile.updated')
    return Response(own_account_data(user))


def counts(rows):
    return {item['status']: item['count'] for item in rows.values('status').annotate(count=Count('pk'))}


@api_view(['GET'])
def summary(request):
    portal = request.query_params.get('portal')
    if not can_access_portal(request.user, portal):
        raise PermissionDenied('No tienes acceso a este espacio.')
    if portal in ['administration', 'operations'] and not portal_authenticated(request):
        raise PermissionDenied('Inicia sesión nuevamente para continuar.')
    result = {'portal': portal}
    if portal == 'administration':
        if request.user.has_perm('accounts.manage_accounts'):
            totals = User.objects.aggregate(
                active=Count('pk', filter=Q(is_active=True), distinct=True),
                inactive=Count('pk', filter=Q(is_active=False), distinct=True),
                volunteers=Count('pk', filter=Q(groups__name='Voluntario', is_active=True), distinct=True),
                requesters=Count('pk', filter=Q(groups__name='Solicitante', is_active=True), distinct=True))
            result['metrics'] = [
                {'label': 'Cuentas activas', 'value': totals['active'], 'target': 'users'},
                {'label': 'Cuentas inactivas', 'value': totals['inactive'], 'target': 'users'},
                {'label': 'Voluntarios', 'value': totals['volunteers'], 'target': 'users'},
                {'label': 'Solicitantes', 'value': totals['requesters'], 'target': 'users'},
            ]
        else:
            result['metrics'] = []
    elif portal == 'operations':
        result['metrics'] = []
        if request.user.has_perm('activities.manage_operations'):
            totals = Participation.objects.filter(event__status='open').aggregate(
                applied=Count('pk', filter=Q(status='applied', event__starts_at__gt=timezone.now())),
                primary=Count('pk', filter=Q(status='confirmed', assignment='primary')),
                backup=Count('pk', filter=Q(status='confirmed', assignment='backup')))
            result['metrics'] += [
                {'label': 'Solicitudes pendientes', 'value': ServiceRequest.objects.filter(Q(email_verified_at__isnull=False) | Q(requester__isnull=False), status__in=['pending', 'in_review']).count(), 'target': 'operations'},
                {'label': 'Eventos abiertos', 'value': 0, 'target': 'operations'},
                {'label': 'Postulaciones por revisar', 'value': totals['applied'], 'target': 'participants'},
                {'label': 'Titulares confirmados', 'value': totals['primary'], 'target': 'participants'},
                {'label': 'Respaldos confirmados', 'value': totals['backup'], 'target': 'participants'},
            ]
        if request.user.has_perm('documents.review_volunteerdocument'):
            # Filled from the same query that loads the preview below.
            result['metrics'].append({'label': 'Documentos por revisar', 'value': 0, 'target': 'document-review'})
    elif portal == 'requester':
        rows = ServiceRequest.objects.filter(requester__user=request.user)
        totals = counts(rows)
        result['metrics'] = [{'label': label, 'value': totals.get(status, 0), 'target': 'my-requests'} for status, label in ServiceRequest.Status.choices]
    else:
        rows = Participation.objects.filter(profile__user=request.user)
        totals = rows.filter(event__status='open').aggregate(
            invited=Count('pk', filter=Q(status='invited', expires_at__gt=timezone.now())),
            primary=Count('pk', filter=Q(status='confirmed', assignment='primary', event__starts_at__gt=timezone.now())),
            backup=Count('pk', filter=Q(status='confirmed', assignment='backup', event__starts_at__gt=timezone.now())),
            applied=Count('pk', filter=Q(status='applied')))
        result['metrics'] = [
            {'label': 'Invitaciones vigentes', 'value': totals['invited'], 'target': 'participations'},
            {'label': 'Titulares confirmados', 'value': totals['primary'], 'target': 'participations'},
            {'label': 'Respaldos confirmados', 'value': totals['backup'], 'target': 'participations'},
            {'label': 'Postulaciones pendientes', 'value': totals['applied'], 'target': 'participations'},
        ]
    if portal in ['administration', 'operations']:
        from django.db.models import Sum, OuterRef, Subquery, Window
        from activities.models import EventPosition
        result['events'] = []
        if request.user.has_perm('activities.manage_operations'):
            capacity = EventPosition.objects.filter(event_id=OuterRef('pk')).order_by().values('event_id').annotate(total=Sum('capacity')).values('total')
            upcoming = Event.objects.filter(status='open', ends_at__gt=timezone.now()).annotate(
                total_capacity=Subquery(capacity),
                open_count=Window(Count('pk', filter=Q(starts_at__gt=timezone.now()))),
                confirmed_count=Count('participations', filter=Q(participations__status='confirmed', participations__assignment='primary')),
                backup_count=Count('participations', filter=Q(participations__status='confirmed', participations__assignment='backup')),
                waiting_count=Count('participations', filter=Q(participations__status='waitlisted'))).order_by('starts_at')[:5]
            upcoming = list(upcoming)
            if portal == 'operations':
                result['metrics'][1]['value'] = upcoming[0].open_count if upcoming else 0
            for event in upcoming:
                result['events'].append({'id': str(event.pk), 'title': event.title, 'commune': event.commune,
                    'starts_at': event.starts_at, 'capacity': event.total_capacity or 0,
                    'confirmed': event.confirmed_count,
                    'backups': event.backup_count, 'waiting': event.waiting_count})
        result['reviews'] = []
        if request.user.has_perm('documents.review_volunteerdocument'):
            from django.db.models import OuterRef, Exists
            newer = VolunteerDocument.objects.filter(profile_id=OuterRef('profile_id'), document_type_id=OuterRef('document_type_id'), version__gt=OuterRef('version'))
            rows = list(VolunteerDocument.objects.filter(Q(status='pending') | Q(status='validated', document_type__requires_safeguarding_review=True, safeguarding_confirmed=False)).exclude(profile__user=request.user).annotate(newer=Exists(newer)).filter(newer=False, original_unavailable_at__isnull=True).select_related('profile__user', 'document_type').annotate(total=Window(Count('pk')))[:3])
            result['reviews'] = [{'id': str(row.pk), 'type_name': row.document_type.name, 'name': row.profile.user.get_full_name(), 'uploaded_at': row.uploaded_at} for row in rows]
            if portal == 'operations':
                result['metrics'][-1]['value'] = rows[0].total if rows else 0
        audit = AuditEvent.objects.select_related('actor').order_by('-created_at', '-pk')
        if portal != 'administration' or not request.user.has_perm('accounts.manage_accounts'):
            audit = audit.filter(Q(action__startswith='event.') | Q(action__startswith='request.') | Q(action__startswith='participation.') | Q(action__startswith='document.'))
        result['audit'] = [{'id': row.pk, 'action': row.action, 'actor': audit_actor_name(row), 'created_at': row.created_at, 'resource': row.resource} for row in audit[:10]]
    return Response(result)


class CatalogSerializer(StrictSerializer):
    id = serializers.IntegerField(min_value=1, required=False)
    revision = serializers.IntegerField(min_value=0, default=0)
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=500, allow_blank=True, default='')
    is_active = serializers.BooleanField()
    required_documents = serializers.ListField(child=serializers.IntegerField(min_value=1), default=list, max_length=50)
    kind = serializers.ChoiceField(choices=Profession.Kind.choices, required=False)
    category = serializers.ChoiceField(choices=Skill.Category.choices, required=False)


def catalog_data(item):
    return {'id': item.pk, 'name': item.name, 'description': item.description, 'is_active': item.is_active, 'revision': item.revision,
            **({'kind': item.kind} if isinstance(item, Profession) else {}),
            **({'category': item.category} if isinstance(item, Skill) else {}),
            'required_documents': [document.pk for document in item.required_documents.all()] if hasattr(item, 'required_documents') else []}


@api_view(['GET', 'POST', 'PUT'])
def catalogs(request, kind):
    model = {'skills': Skill, 'professions': Profession, 'documents': DocumentType}.get(kind)
    if model is None:
        raise ValidationError('Catálogo no válido.')
    operation = {'GET': 'view', 'POST': 'add', 'PUT': 'change'}[request.method]
    if not request.user.has_perm(f'volunteers.{operation}_{model._meta.model_name}') or not portal_authenticated(request):
        raise PermissionDenied('No tienes acceso a este catálogo.')
    if request.method == 'GET':
        rows = model.objects.all()
        if kind != 'documents':
            rows = rows.prefetch_related('required_documents')
        return Response({'results': [catalog_data(item) for item in rows], 'documents': list(DocumentType.objects.filter(is_active=True).values('id', 'name'))})
    serializer = CatalogSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    values = dict(serializer.validated_data)
    identifier = values.pop('id', None)
    revision = values.pop('revision')
    if (request.method == 'POST' and identifier is not None) or (request.method == 'PUT' and identifier is None):
        raise ValidationError('Envía un identificador solo al editar una entrada existente.')
    document_ids = values.pop('required_documents')
    if kind != 'skills' and 'category' in values:
        raise ValidationError('Solo las habilidades tienen categoría.')
    if kind != 'professions' and 'kind' in values:
        raise ValidationError('Solo las profesiones tienen tipo de formación.')
    if kind == 'documents' and document_ids:
        raise ValidationError('Un tipo documental no admite requisitos.')
    if len(set(document_ids)) != len(document_ids) or DocumentType.objects.filter(pk__in=document_ids).count() != len(document_ids):
        raise ValidationError('Requisitos documentales no válidos.')
    try:
        with transaction.atomic():
            item = get_object_or_404(model.objects.select_for_update(), pk=identifier) if request.method == 'PUT' else model()
            if identifier and item.revision != revision:
                from activities.services import Conflict
                raise Conflict('Este catálogo cambió en otra sesión. Recarga antes de guardar.')
            from volunteers.signals import DEGREE_NAME, SKILL_DOCUMENTS
            protected_documents = {DEGREE_NAME.casefold()} | {
                name.casefold() for entries in SKILL_DOCUMENTS.values() for name, _ in entries}
            old_name = item.name.strip().casefold()
            if kind == 'documents' and (old_name in protected_documents or values['name'].strip().casefold() in protected_documents):
                if (identifier and old_name != values['name'].strip().casefold()) or not values['is_active']:
                    raise ValidationError('Este documento pertenece a una regla obligatoria y no se puede renombrar ni desactivar.')
            if kind == 'skills' and old_name in SKILL_DOCUMENTS and old_name != values['name'].strip().casefold():
                raise ValidationError('Esta habilidad tiene una regla de resguardo. Desactívala si ya no se utiliza y crea otra entrada para una habilidad distinta.')
            for key, value in values.items():
                setattr(item, key, value)
            if kind == 'professions':
                if item.name.strip().casefold() == 'otro oficio':
                    item.name = 'Otro oficio'
                    item.kind = Profession.Kind.OTHER
                elif item.kind == Profession.Kind.OTHER:
                    raise ValidationError('La opción Otro oficio no se puede convertir en una carrera. Crea una entrada nueva.')
            if identifier:
                item.revision += 1
            item.save()
            if kind != 'documents':
                item.required_documents.set(document_ids)
            AuditEvent.objects.create(actor=request.user, action='catalog.updated', resource=f'{kind}:{item.pk}')
    except IntegrityError:
        raise ValidationError('Ya existe una entrada con ese nombre.')
    return Response(catalog_data(item), status=201 if request.method == 'POST' else 200)


class RestrictionSerializer(StrictSerializer):
    id = serializers.IntegerField(min_value=1)
    restricted = serializers.BooleanField()
    reason = serializers.CharField(min_length=8, max_length=1000)
    until = serializers.DateField(required=False, allow_null=True, default=None)
    revision = serializers.IntegerField(min_value=0, default=0)

    def validate(self, attrs):
        if attrs['until'] and (not attrs['restricted'] or attrs['until'] < timezone.localdate()):
            raise ValidationError({'until': 'Selecciona una fecha de término vigente solo al aplicar una restricción.'})
        return attrs


def restriction_data(profile):
    return {'restricted': profile.participation_restricted, 'reason': profile.restriction_reason,
            'restriction_expires_at': profile.restriction_expires_at, 'restriction_revision': profile.restriction_revision}


@api_view(['GET', 'POST'])
def volunteers(request):
    require_operator(request)
    if request.method == 'POST':
        serializer = RestrictionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            profile = get_object_or_404(VolunteerProfile.objects.select_for_update(), pk=serializer.validated_data['id'])
            if profile.restriction_revision != serializer.validated_data['revision']:
                raise Conflict('La restricción cambió en otra sesión. Vuelve a abrir la ficha.')
            previous = {'participation_restricted': profile.participation_restricted,
                        'restriction_expires_at': profile.restriction_expires_at.isoformat() if profile.restriction_expires_at else None}
            profile.is_restricted = serializer.validated_data['restricted']
            profile.restriction_reason = serializer.validated_data['reason']
            until = serializer.validated_data['until']
            profile.restriction_expires_at = timezone.make_aware(datetime.combine(until, time.max), ZoneInfo(settings.TIME_ZONE)) if until else None
            profile.restriction_revision += 1
            profile.save(update_fields=['is_restricted', 'restriction_reason', 'restriction_expires_at', 'restriction_revision'])
            AuditEvent.objects.create(actor=request.user, action='volunteer.restriction.updated', resource=f'profile:{profile.pk}')
            AccountChange.objects.create(actor=request.user, target=profile.user, action='participation_restriction',
                reason=profile.restriction_reason, fields_changed=['participation_restricted', 'restriction_expires_at'],
                before_access=previous, after_access={'participation_restricted': profile.participation_restricted,
                    'restriction_expires_at': profile.restriction_expires_at.isoformat() if profile.restriction_expires_at else None})
            status = 'Se actualizó una restricción de participación en tu cuenta.' if profile.is_restricted else 'Se retiró la restricción de participación de tu cuenta.'
            Notification.objects.create(user=profile.user, target='participations', message=f'{status} Revisa el estado en tu espacio.')
    from activities.views import pagination
    rows = VolunteerProfile.objects.filter(user__groups__name='Voluntario').select_related('user').order_by('user__first_name', 'pk')
    query = request.query_params.get('q', '')[:100].strip()
    if query:
        rows = rows.filter(Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query) | Q(commune__icontains=query))
    restriction = request.query_params.get('restricted', '')
    if restriction not in ['', 'true', 'false']:
        raise ValidationError('Filtro de estado no válido.')
    if restriction:
        active = Q(is_restricted=True) & (Q(restriction_expires_at__isnull=True) | Q(restriction_expires_at__gt=timezone.now()))
        rows = rows.filter(active) if restriction == 'true' else rows.exclude(active)
    page, items = pagination(request, rows)
    return Response({'results': [{'id': profile.pk, 'name': profile.user.get_full_name(), 'commune': profile.commune,
                                 **restriction_data(profile)} for profile in items], 'total': rows.count(), 'page': page})


@api_view(['GET'])
def volunteer_detail(request, profile_id):
    require_operator(request)
    profile = get_object_or_404(VolunteerProfile.objects.select_related('user'), pk=profile_id, user__groups__name='Voluntario')
    attended = profile.participations.filter(attendance='present', assignment='primary', event__status='finished').select_related('event')
    hours = sum((item.event.ends_at - item.event.starts_at).total_seconds() / 3600 for item in attended)
    result = {'id': profile.pk, 'name': profile.user.get_full_name(), 'email': profile.user.email,
              'commune': profile.commune, **restriction_data(profile),
              'skills': list(profile.declared_skills.values_list('skill__name', flat=True)),
              'professions': list(profile.declared_professions.values_list('profession__name', flat=True)),
              'other_trade': profile.other_trade, 'without_university_degree': profile.without_university_degree,
              'attended_events': attended.count(), 'recorded_hours': round(hours, 1),
              'availability': list(profile.availability_slots.values('weekday', 'start_time', 'end_time')),
              'participations': [{'title': item.event.title, 'position': item.position.name, 'status': item.status, 'assignment': item.assignment,
                                  'starts_at': item.event.starts_at, 'attendance': item.attendance}
                                 for item in profile.participations.select_related('event', 'position')[:6]],
              'restriction_history': list(AccountChange.objects.filter(target=profile.user, action='participation_restriction')[:5].values('reason', 'created_at', 'after_access', 'actor_id', 'actor__first_name', 'actor__last_name'))}
    if request.user.has_perm('documents.review_volunteerdocument'):
        from documents.services import document_data
        latest = {}
        for document in profile.documents.select_related('document_type').order_by('document_type_id', '-version'):
            latest.setdefault(document.document_type_id, document)
        result['documents'] = [document_data(document) for document in latest.values()]
    if profile.whatsapp_opt_in_at and profile.phone:
        phone = ''.join(character for character in profile.phone if character.isdigit())
        if 8 <= len(phone) <= 15:
            result['whatsapp_url'] = f'https://wa.me/{phone}'
    return Response(result)
