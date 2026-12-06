"""Explicit, additive presentation data; never sends messages or creates participants."""
from datetime import date
import json
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import AuditEvent, User
from activities.community_program import schedule
from activities.models import Event, EventPosition, EventTransition, RequestTransition, ServiceRequest
from volunteers.catalog_defaults import SKILLS
from volunteers.models import Skill


def identifier(batch, kind, index):
    return uuid5(NAMESPACE_URL, f'fundacion:annual-program:{batch}:{kind}:{index}')


class Command(BaseCommand):
    help = 'Prepara 24 convocatorias y amplía habilidades; vista previa por defecto, sin borrar registros.'

    def add_arguments(self, parser):
        parser.add_argument('--start-date', required=True, type=date.fromisoformat)
        parser.add_argument('--actor', type=UUID)
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--acknowledge-presentation', action='store_true')
        parser.add_argument('--reference-locations', type=Path, help='JSON de referencias comunales verificadas; no domicilios.')

    def handle(self, *args, **options):
        start = options['start_date']
        if start < timezone.localdate():
            raise CommandError('La fecha inicial no puede estar en el pasado.')
        try:
            plan = list(schedule(start))
        except ValueError as error:
            raise CommandError(str(error)) from error
        batch = start.isoformat()
        locations = {}
        if options.get('reference_locations'):
            from accounts.geography import point
            try:
                raw = json.loads(options['reference_locations'].read_text(encoding='utf-8'))
                for commune, reference in raw.items():
                    latitude, longitude = point(reference['latitude'], reference['longitude'])
                    if latitude is None or not (-57 <= float(latitude) <= -17 and -76 <= float(longitude) <= -66):
                        raise ValueError()
                    label = str(reference['source'])[:200]
                    locations[commune] = (latitude, longitude, label)
            except (OSError, ValueError, TypeError, KeyError, AttributeError, ValidationError) as error:
                raise CommandError('Referencias inválidas. No se realizaron cambios.') from error
        existing = Event.objects.filter(pk__in=[identifier(batch, 'event', i) for i, *_ in plan]).count()
        self.stdout.write(f'Plan: 12 meses, 24 actividades; {existing} existentes; {len(SKILLS)} habilidades de referencia.')
        for _, (title, commune, *_), begins, _ in plan:
            self.stdout.write(f'{begins.date()} | {commune} | {title}')
        if not options['apply']:
            self.stdout.write('Vista previa: sin cambios. Para aplicar exige actor autorizado y reconocimiento del uso de presentación.')
            return
        if not options['acknowledge_presentation'] or not options['actor']:
            raise CommandError('Indica --actor y --acknowledge-presentation. No se presentan como convenios o solicitudes reales.')
        with transaction.atomic():
            actor = User.objects.select_for_update().filter(pk=options['actor'], is_active=True).first()
            if not actor or not (actor.has_perm('accounts.manage_accounts') or actor.has_perm('activities.manage_operations')):
                raise CommandError('El responsable debe ser una cuenta activa autorizada para administrar o coordinar.')
            prior = AuditEvent.objects.filter(action='program.presentation.prepared', resource=batch).exists()
            skills = {}
            for name, category, description in SKILLS:
                skill, created = Skill.objects.get_or_create(name__iexact=name,
                    defaults={'name': name, 'category': category, 'description': description})
                changed = False
                if not created and not prior:
                    if skill.category == 'community' and category != 'community':
                        skill.category = category
                        changed = True
                    if not skill.description:
                        skill.description = description
                        changed = True
                    if changed:
                        skill.revision += 1
                        skill.save(update_fields=['category', 'description', 'revision'])
                if created or changed:
                    AuditEvent.objects.create(actor=actor, action='catalog.updated', resource=f'skills:{skill.pk}')
                skills[name] = skill
            created_count = 0
            for i, (title, commune, primary_skill, secondary_skill), begins, ends in plan:
                event_id = identifier(batch, 'event', i)
                if Event.objects.filter(pk=event_id).exists():
                    continue  # Preserve edits, cancellations and all subsequent history.
                address = f'Sector comunitario de {commune}; punto de encuentro por confirmar'
                notes = ('Programación ficticia autorizada para la presentación académica. '
                    'No acredita solicitudes recibidas, alianzas ni compromisos con terceros. '
                    'Confirmar lugar, recursos, responsables y permisos antes de una ejecución real. '
                    f'Lote: {batch}.')
                latitude, longitude, reference_label = locations.get(commune, (None, None, ''))
                if reference_label:
                    notes += f' Referencia comunal aproximada (no sede confirmada): {reference_label}.'
                description = (f'{title}. Trabajo colaborativo en equipos con orientación de coordinación. '
                    f'Tareas de {primary_skill.lower()} y {secondary_skill.lower()}. '
                    'Puedes colaborar en organización y materiales sin realizar esfuerzos de carga. '
                    'La coordinación informará los materiales y el punto de encuentro antes de confirmar la participación. ')
                if 'escombros' in title.lower() or 'residuos' in title.lower() or 'patios' in title.lower():
                    description += 'Solo residuos comunes y escombros livianos: sin demolición, asbesto, residuos peligrosos ni maquinaria. '
                if 'perros' in title.lower() or 'animales' in title.lower() or 'adopción' in title.lower():
                    description += 'Actividades supervisadas, sin procedimientos veterinarios ni manejo de animales de riesgo. '
                description += 'No incluye atención clínica, trabajos eléctricos ni labores en altura.'
                if latitude is not None:
                    description += ' El mapa muestra una referencia de la comuna, no un punto de encuentro confirmado.'
                source = ServiceRequest.objects.create(id=identifier(batch, 'request', i),
                    submission_id=identifier(batch, 'submission', i), requester_type='institution',
                    contact_name=actor.get_full_name() or 'Coordinación', organization='Fundación Apoyo Comunitario',
                    email=actor.email, phone='', description=notes, quantity=10, starts_at=begins, ends_at=ends,
                    address=address, commune=commune, observations=notes, privacy_accepted_at=timezone.now(),
                    status=ServiceRequest.Status.APPROVED)
                RequestTransition.objects.create(request=source, actor=actor, from_status='pending', to_status='approved',
                    reason='Carga interna autorizada de un escenario de presentación; no representa una solicitud externa recibida.')
                event = Event.objects.create(id=event_id, request=source, title=title,
                    public_description=description, starts_at=begins, ends_at=ends, address=address,
                    commune=commune, internal_notes=notes, status=Event.Status.OPEN, revision=1,
                    latitude=latitude, longitude=longitude)
                # Only supplied, verified communal references; never invented addresses.
                main = EventPosition.objects.create(event=event, name='Apoyo a la jornada', capacity=6)
                main.desired_skills.set([skills[primary_skill], skills[secondary_skill]])
                support = EventPosition.objects.create(event=event, name='Organización y materiales', capacity=4)
                support.desired_skills.set([skills['Apoyo logístico'], skills['Trabajo en equipo']])
                EventTransition.objects.create(event=event, actor=actor, from_status='draft', to_status='open',
                    reason='Publicación autorizada para presentación académica; logística pendiente de confirmar.')
                AuditEvent.objects.create(actor=actor, action='event.created', resource=f'event:{event.pk}')
                created_count += 1
            if not prior:
                AuditEvent.objects.create(actor=actor, action='program.presentation.prepared', resource=batch)
        self.stdout.write(self.style.SUCCESS(f'Creadas {created_count} actividades; sin participantes, notificaciones ni mensajes. Historial previo conservado.'))
