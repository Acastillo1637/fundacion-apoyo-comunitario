"""Record an incident for an absent original without altering its historical review."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.models import User, AuditEvent
from documents.models import VolunteerDocument
from documents.storage import private_storage


class Command(BaseCommand):
    help = 'Registrar original ausente; requiere responsable autorizado, IDs explícitos y --apply.'

    def add_arguments(self, parser):
        parser.add_argument('--document-id', action='append', required=True)
        operator = parser.add_mutually_exclusive_group(required=True)
        operator.add_argument('--actor-email')
        operator.add_argument('--authorized-maintenance',
                              help='Referencia explícita de autorización para operación técnica; actor de sistema, sin suplantar usuarios.')
        parser.add_argument('--apply', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            actor = None
            responsible = options.get('authorized_maintenance', '')
            if options.get('actor_email'):
                actor = User.objects.get(email__iexact=options['actor_email'], is_active=True)
                if not actor.has_perm('documents.review_volunteerdocument'):
                    raise ValueError()
                responsible = 'Revisión documental autorizada en la plataforma.'
            if not 8 <= len(responsible.strip()) <= 200:
                raise ValueError()
            import uuid
            identifiers = {uuid.UUID(value) for value in options['document_id']}
            documents = list(VolunteerDocument.objects.select_for_update().filter(pk__in=identifiers))
            if len(documents) != len(identifiers):
                raise ValueError()
            storage = private_storage()
            changed = 0
            for document in documents:
                if document.original_unavailable_at:
                    continue
                try:
                    with storage.open(document.storage_key, 'rb'):
                        pass
                except FileNotFoundError:
                    pass
                else:
                    raise ValueError('El archivo existe; no se registra como ausente.')
                if options['apply']:
                    document.original_unavailable_at = timezone.now()
                    document.original_unavailable_by = actor
                    document.original_unavailable_reason = 'Original no localizado durante la recuperación.'
                    document.original_unavailable_responsible = responsible.strip()
                    document.save(update_fields=['original_unavailable_at', 'original_unavailable_by', 'original_unavailable_reason', 'original_unavailable_responsible'])
                    AuditEvent.objects.create(actor=actor, action='document.original_unavailable', resource=f'document:{document.pk}')
                changed += 1
            self.stdout.write(f'Originales ausentes comprobados: {changed}. Aplicado: {bool(options["apply"])}. Historial conservado.')
        except Exception:
            raise CommandError('No se pudo registrar la incidencia. Revisa responsable, IDs y almacenamiento; no se aplicaron cambios parciales.') from None
