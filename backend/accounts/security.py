from allauth.account.internal.flows.login import get_authentication_records


def portal_authenticated(request):
    records = get_authentication_records(request, request.user)
    if any(record.get('method') == 'mfa' for record in records):
        return True
    has_mfa = getattr(request.user, 'session_has_mfa', None)
    if has_mfa is None:
        has_mfa = request.user.authenticator_set.exists()
    return (not has_mfa
            and any(record.get('method') == 'password' for record in records))
