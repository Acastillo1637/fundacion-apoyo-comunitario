from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from accounts.models import AuditEvent, VolunteerProfile
from accounts.security import portal_authenticated
from .models import VolunteerDocument


def can_review(request):
    return request.user.has_perm('documents.review_volunteerdocument') and portal_authenticated(request)


def require_reviewer(request):
    if not can_review(request):
        raise PermissionDenied('La revisión documental requiere permiso específico y una sesión vigente.')


def document_data(document):
    return {
        'id': str(document.pk), 'document_type': document.document_type_id,
        'type_name': document.document_type.name, 'version': document.version,
        'status': document.effective_status, 'uploaded_at': document.uploaded_at,
        'reviewed_at': document.reviewed_at, 'observation': document.observation,
        'reviewer_id': str(document.reviewer_id) if document.reviewer_id else None,
        'requires_safeguarding_review': document.document_type.requires_safeguarding_review,
        'safeguarding_confirmed': document.safeguarding_confirmed,
        'expires_on': document.expires_on, 'scan_status': document.scan_status,
        'size': document.size,
        'historical_status': document.status,
        'original_available': not bool(document.original_unavailable_at),
        'original_unavailable_at': document.original_unavailable_at,
        'original_unavailable_reason': document.original_unavailable_reason,
        'original_unavailable_responsible': document.original_unavailable_responsible,
        'download_url': None if document.original_unavailable_at else f'/api/documents/{document.pk}/download/',
    }


@transaction.atomic
def review_document(request, document_id, data):
    require_reviewer(request)
    # Bloqueo en el mismo orden que la carga: perfil y después versión.
    identity = get_object_or_404(VolunteerDocument, pk=document_id)
    profile = VolunteerProfile.objects.select_for_update().get(pk=identity.profile_id)
    document = VolunteerDocument.objects.select_for_update().select_related('document_type').get(pk=document_id)
    if document.original_unavailable_at:
        raise ValidationError('El original no está disponible. Solicita una nueva versión; el historial se conserva.')
    if profile.user_id == request.user.pk:
        raise PermissionDenied('No puedes revisar tus propios documentos.')
    if document.status != VolunteerDocument.Status.PENDING and not (
            document.status == VolunteerDocument.Status.VALIDATED and
            document.document_type.requires_safeguarding_review and not document.safeguarding_confirmed):
        raise ValidationError('Esta versión ya fue revisada. La decisión no puede sobrescribirse.')
    if VolunteerDocument.objects.filter(profile=profile, document_type=document.document_type, version__gt=document.version).exists():
        raise ValidationError('Hay una versión más reciente. Revisa el archivo nuevo.')
    from django.conf import settings
    if not settings.DEBUG and document.scan_status != 'clean':
        raise ValidationError('Se requiere análisis antimalware antes de revisar este documento.')
    safeguarding = document.document_type.requires_safeguarding_review
    if safeguarding and data['decision'] == 'validated':
        if not data.get('safeguarding_confirmed'):
            raise ValidationError({'safeguarding_confirmed': 'Confirma la revisión de identidad, antecedentes e inhabilidades antes de aprobar.'})
        if not data['expires_on'] or data['expires_on'] <= timezone.localdate():
            raise ValidationError({'expires_on': 'Indica hasta qué fecha futura se deberá renovar esta revisión de resguardo.'})
        if len(data['observation'].strip()) < 8:
            raise ValidationError({'observation': 'Registra una conclusión de revisión sin detallar información penal sensible.'})
    document.status = data['decision']
    document.observation = data['observation']
    document.expires_on = data['expires_on']
    document.reviewer = request.user
    document.reviewed_at = timezone.now()
    document.safeguarding_confirmed = safeguarding and data['decision'] == 'validated' and data.get('safeguarding_confirmed', False)
    document.save(update_fields=['status', 'observation', 'expires_on', 'reviewer', 'reviewed_at', 'safeguarding_confirmed'])
    AuditEvent.objects.create(actor=request.user, action=f'document.{document.status}', resource=f'document:{document.pk}')
    from activities.models import Notification
    decision = 'aprobado' if document.status == VolunteerDocument.Status.VALIDATED else 'observado'
    Notification.objects.create(user=profile.user, target='documents',
        message=f'Tu documento {document.document_type.name} (versión {document.version}) fue {decision}. Revisa el resultado y las observaciones en Mis documentos.')
    return document
