"""Copy verified originals without changing rows or deleting source files."""
import hashlib
import hmac
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from documents.models import VolunteerDocument
from documents.supabase_storage import SupabasePrivateStorage


class Command(BaseCommand):
    help = 'Comprueba originales locales; --apply copia a Storage privado sin borrar ni modificar registros.'

    def add_arguments(self, parser):
        parser.add_argument('--source-dir', type=Path, required=True)
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--document-id', action='append', default=[],
                            help='Limitar la recuperación a IDs concretos; repetible, sin omitir errores de esos IDs.')

    def handle(self, *args, **options):
        root = options['source_dir'].resolve()
        if not root.is_dir():
            raise CommandError('El directorio de origen privado no existe.')
        target = SupabasePrivateStorage() if options['apply'] else None
        if target:
            target.check_private_bucket()
        checked = copied = existing = 0
        try:
            documents = VolunteerDocument.objects.only('storage_key', 'size', 'checksum')
            if options['document_id']:
                import uuid
                identifiers = {uuid.UUID(value) for value in options['document_id']}
                documents = documents.filter(pk__in=identifiers)
                if documents.count() != len(identifiers):
                    raise ValueError('No existen todos los documentos solicitados.')
            for document in documents.iterator(chunk_size=100):
                SupabasePrivateStorage.validate_name(document.storage_key)
                source = root / document.storage_key
                if source.is_symlink() or not source.resolve().is_relative_to(root):
                    raise ValueError()
                if not 0 < document.size <= settings.DOCUMENT_MAX_BYTES or source.stat().st_size != document.size:
                    raise ValueError()
                with source.open('rb') as file:
                    data = file.read(settings.DOCUMENT_MAX_BYTES + 1)
                digest = hashlib.sha256(data).hexdigest()
                if len(data) != document.size or not hmac.compare_digest(digest, document.checksum):
                    raise ValueError()
                checked += 1
                if target:
                    try:
                        with target.open(document.storage_key) as file:
                            remote = file.read(settings.DOCUMENT_MAX_BYTES + 1)
                    except FileNotFoundError:
                        target.save(document.storage_key, ContentFile(data))
                        with target.open(document.storage_key) as file:
                            remote = file.read(settings.DOCUMENT_MAX_BYTES + 1)
                        copied += 1
                    else:
                        existing += 1
                    if not hmac.compare_digest(hashlib.sha256(remote).hexdigest(), digest):
                        raise ValueError()
        except Exception:
            raise CommandError(f'Copia detenida: comprobados={checked}, copiados={copied}, existentes={existing}. '
                'Revisa originales, integridad y Storage. No se borró el origen ni se cambiaron registros. '
                'Puede haber copias parciales; el comando admite reanudación.') from None
        self.stdout.write(f'{"Copia" if target else "Simulación sin conexión a Storage"}: '
                          f'comprobados={checked}, copiados={copied}, existentes={existing}. '
                          'Origen y registros sin cambios.')
