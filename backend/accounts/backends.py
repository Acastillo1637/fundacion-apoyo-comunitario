from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import Permission
from django.db.models import Exists, OuterRef
from django.utils.crypto import constant_time_compare


class OptimizedModelBackend(ModelBackend):
    """Keep Django's permission semantics, union direct and group grants in SQL."""

    def get_user(self, user_id):
        # Current facts, read with the user on EVERY request. Never cache access
        # or MFA across requests; avoid separate remote EXISTS round trips.
        from allauth.mfa.models import Authenticator
        from .models import User, VolunteerProfile, RequesterProfile
        try:
            user = User.objects.annotate(
                session_has_mfa=Exists(Authenticator.objects.filter(user_id=OuterRef('pk'))),
                session_has_volunteer=Exists(VolunteerProfile.objects.filter(user_id=OuterRef('pk'))),
                session_has_requester=Exists(RequesterProfile.objects.filter(user_id=OuterRef('pk'))),
            ).get(pk=user_id)
        except User.DoesNotExist:
            return None
        return user if self.user_can_authenticate(user) else None

    def authenticate(self, request, username=None, password=None, **kwargs):
        user = super().authenticate(request, username=username, password=password, **kwargs)
        if user is None:
            return None
        # Password verification can run without a borrowed connection. Read
        # current credentials/activation before creating the authenticated
        # session so a concurrent password change cannot authenticate a stale
        # user object. Hash validation/upgrade remains Django's implementation.
        try:
            current = type(user)._default_manager.using(user._state.db).get(pk=user.pk)
        except type(user).DoesNotExist:
            return None
        return current if self.user_can_authenticate(current) and constant_time_compare(user.password, current.password) else None

    def get_all_permissions(self, user_obj, obj=None):
        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:
            return set()
        if not hasattr(user_obj, '_perm_cache'):
            fields = ('content_type__app_label', 'codename')
            permissions = Permission.objects.order_by().values_list(*fields)
            if not user_obj.is_superuser:
                permissions = permissions.filter(user=user_obj).union(
                    Permission.objects.filter(group__user=user_obj).order_by().values_list(*fields))
            user_obj._perm_cache = {f'{app}.{codename}' for app, codename in permissions}
        return user_obj._perm_cache
