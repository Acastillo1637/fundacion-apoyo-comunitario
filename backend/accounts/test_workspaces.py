from allauth.account.models import EmailAddress
from allauth.mfa.totp.internal.auth import TOTP, format_hotp_value, generate_totp_secret, hotp_value, yield_hotp_counters_from_time
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.test import Client, TestCase

from activities.test_participation import authenticate_operator
from volunteers.models import DocumentType, Skill
from volunteers.tests import make_profile
from .models import AuditEvent, User


class UnifiedLoginTests(TestCase):
    def setUp(self):
        call_command('setup_roles', verbosity=0)
        self.password = 'Long-test-password-52953!'
        self.user = User.objects.create_user('admin-unified@example.org', self.password)
        self.user.groups.add(Group.objects.get(name='Administrador general'))
        EmailAddress.objects.create(user=self.user, email=self.user.email, primary=True, verified=True)

    def login(self, **changes):
        return self.client.post('/api/login/', {'email': self.user.email, 'password': self.password, **changes}, content_type='application/json')

    def test_one_login_opens_admin_operations_and_catalogs(self):
        self.assertEqual(self.login().status_code, 200)
        for path in ['management/users/', 'management/catalogs/skills/', 'activities/operations/requests/', 'documents/review-queue/', 'workspace-summary/?portal=administration']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get('/api/' + path).status_code, 200)

    def test_enrolled_totp_cannot_be_bypassed_and_works_inline(self):
        secret = generate_totp_secret()
        TOTP.activate(self.user, secret)
        response = self.login()
        self.assertEqual(response.status_code, 409)
        self.assertTrue(response.json()['mfa_required'])
        self.assertNotIn('_auth_user_id', self.client.session)
        code = format_hotp_value(hotp_value(secret, next(yield_hotp_counters_from_time())))
        self.assertEqual(self.login(code=code).status_code, 200)
        self.assertEqual(self.client.get('/api/management/users/').status_code, 200)
        self.client.logout()
        self.assertEqual(self.login(code=code).status_code, 400)

    def test_wrong_factor_does_not_start_session(self):
        TOTP.activate(self.user, generate_totp_secret())
        self.assertEqual(self.login(code='invalid').status_code, 400)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_recovery_code_works_once_inline(self):
        codes = RecoveryCodes.activate(self.user)
        code = codes.get_unused_codes()[0]
        self.assertEqual(self.login(code=code).status_code, 200)
        self.client.logout()
        self.assertEqual(self.login(code=code).status_code, 400)

    def test_enrolling_factor_invalidates_password_only_portal_authorization(self):
        self.login()
        TOTP.activate(self.user, generate_totp_secret())
        self.assertEqual(self.client.get('/api/management/users/').status_code, 403)


class WorkspaceTests(TestCase):
    def setUp(self):
        call_command('setup_roles', verbosity=0)
        self.user = User.objects.create_user('workspace@example.org')
        self.user.groups.add(Group.objects.get(name='Administrador general'))
        authenticate_operator(self.client, self.user)

    def test_admin_counts_real_accounts(self):
        response = self.client.get('/api/workspace-summary/?portal=administration')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['metrics'][0]['value'], 1)

    def test_audit_distinguishes_system_public_and_authenticated_actions(self):
        expected = {}
        for action, actor, label in [
            ('event.finished.automatic', None, 'Sistema'),
            ('document.original_unavailable', None, 'Sistema'),
            ('request.created', None, 'Portal público'),
            ('request.email_verified', None, 'Portal público'),
            ('event.created', self.user, 'Cuenta autenticada'),
        ]:
            row = AuditEvent.objects.create(action=action, actor=actor)
            expected[row.pk] = label
        response = self.client.get('/api/workspace-summary/?portal=administration')
        self.assertEqual(response.status_code, 200)
        actual = {row['id']: row['actor'] for row in response.json()['audit']}
        for key, label in expected.items():
            self.assertEqual(actual[key], label)

    def test_volunteer_cannot_read_staff_summary_or_catalogs(self):
        profile = make_profile('workspace-volunteer@example.org')
        self.client.force_login(profile.user)
        for path in ['workspace-summary/?portal=administration', 'management/catalogs/skills/', 'operations/volunteers/']:
            self.assertEqual(self.client.get('/api/' + path).status_code, 403)
        self.assertEqual(self.client.get('/api/workspace-summary/?portal=volunteer').status_code, 200)

    def test_catalog_create_edit_deactivate_and_unique_name(self):
        document = DocumentType.objects.create(name='Certificado de ejemplo')
        data = {'name': 'Habilidad de ejemplo', 'description': 'Descripcion', 'is_active': True, 'required_documents': [document.pk]}
        response = self.client.post('/api/management/catalogs/skills/', data, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Skill.objects.get().required_documents.get(), document)
        self.assertEqual(self.client.post('/api/management/catalogs/skills/', data, content_type='application/json').status_code, 400)
        data.update(id=response.json()['id'], is_active=False)
        self.assertEqual(self.client.put('/api/management/catalogs/skills/', data, content_type='application/json').status_code, 200)
        self.assertFalse(Skill.objects.get().is_active)
        self.assertTrue(AuditEvent.objects.filter(action='catalog.updated').exists())

    def test_catalog_rejects_extra_fields_and_invalid_documents(self):
        data = {'name': 'Prueba', 'is_active': True, 'is_superuser': True}
        self.assertEqual(self.client.post('/api/management/catalogs/skills/', data, content_type='application/json').status_code, 400)
        data.pop('is_superuser')
        data['required_documents'] = [99999]
        self.assertEqual(self.client.post('/api/management/catalogs/skills/', data, content_type='application/json').status_code, 400)

    def test_restriction_requires_reason_and_updates_audit(self):
        profile = make_profile('restricted@example.org')
        data = {'id': profile.pk, 'restricted': True, 'reason': ''}
        self.assertEqual(self.client.post('/api/operations/volunteers/', data, content_type='application/json').status_code, 400)
        data['reason'] = 'Restriccion temporal de prueba'
        self.assertEqual(self.client.post('/api/operations/volunteers/', data, content_type='application/json').status_code, 200)
        profile.refresh_from_db()
        self.assertTrue(profile.is_restricted)
        self.assertTrue(AuditEvent.objects.filter(action='volunteer.restriction.updated').exists())

    def test_mutations_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        authenticate_operator(client, self.user)
        self.assertEqual(client.post('/api/management/catalogs/skills/', {}, content_type='application/json').status_code, 403)
        self.assertEqual(client.post('/api/activities/notifications/', {'read_all': True}, content_type='application/json').status_code, 403)

    def test_own_account_name_edit_updates_revision_without_access_changes(self):
        data = {'first_name': 'Nombre', 'last_name': 'Nuevo', 'revision': 0, 'phone': '977020104'}
        response = self.client.patch('/api/account-profile/', data, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['management_revision'], 1)
        self.assertEqual(response.json()['roles'], ['Administrador general'])
        self.assertEqual(self.client.patch('/api/account-profile/', data, content_type='application/json').status_code, 409)
        data.update(revision=1, roles=['Voluntario'])
        self.assertEqual(self.client.patch('/api/account-profile/', data, content_type='application/json').status_code, 400)

    def test_catalog_and_restriction_malformed_input_returns_validation_error(self):
        for path, method, data in [('management/catalogs/skills/', 'put', {'id': 'invalid', 'name': 'Prueba', 'is_active': True}),
                                   ('management/catalogs/skills/', 'post', []),
                                   ('operations/volunteers/', 'post', {'id': 'invalid', 'restricted': True, 'reason': 'Motivo de prueba'})]:
            self.assertEqual(getattr(self.client, method)('/api/' + path, data, content_type='application/json').status_code, 400)

    def test_directory_detail_requires_operator_and_documents_permission(self):
        profile = make_profile('directory-detail@example.org')
        path = f'/api/operations/volunteers/{profile.pk}/'
        self.assertEqual(self.client.get(path).status_code, 200)
        operator = User.objects.create_user('limited-directory@example.org')
        operator.user_permissions.add(Permission.objects.get(codename='manage_operations'))
        authenticate_operator(self.client, operator)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('documents', response.json())
        self.assertNotIn('whatsapp_url', response.json())
        self.client.force_login(profile.user)
        self.assertEqual(self.client.get(path).status_code, 403)

    def test_directory_filter_and_summary_use_real_scoped_records(self):
        first = make_profile('directory-first@example.org')
        second = make_profile('directory-second@example.org')
        second.is_restricted = True
        second.save(update_fields=['is_restricted'])
        response = self.client.get('/api/operations/volunteers/?restricted=true')
        self.assertEqual([row['id'] for row in response.json()['results']], [second.pk])
        self.assertEqual(self.client.get('/api/operations/volunteers/?restricted=invalid').status_code, 400)
        self.client.force_login(first.user)
        self.assertEqual(self.client.get('/api/workspace-summary/?portal=operations').status_code, 403)


class OwnAccountContactTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('contact-owner@example.org', first_name='Paula', last_name='Ríos')
        self.other = User.objects.create_user('contact-other@example.org', contact_phone='+56987654321', contact_address='Dirección ajena privada')
        self.client.force_login(self.user)

    def payload(self, **changes):
        return {'first_name':'Paula', 'last_name':'Ríos', 'revision':0,
                'phone':'977020104', 'commune':'renca', 'address':'Oficina comunitaria 12', **changes}

    def test_contact_persists_and_only_owner_receives_it(self):
        response = self.client.patch('/api/account-profile/', self.payload(), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        result = self.client.get('/api/account-profile/?user_id='+str(self.other.pk)).json()
        self.assertEqual(result['id'], str(self.user.pk))
        self.assertEqual(result['contact'], {'phone':'+56977020104', 'commune':'Renca', 'address':'Oficina comunitaria 12'})
        self.assertEqual(result['management_revision'], 1)
        self.assertNotIn('Dirección ajena', str(result))
        self.assertNotIn('contact', self.client.get('/api/session/').json()['user'])
        self.assertTrue(AuditEvent.objects.filter(actor=self.user, action='account.profile.updated').exists())
        self.assertNotIn('Oficina comunitaria', str(list(AuditEvent.objects.values())))

    def test_cellphone_is_required_without_changing_existing_account(self):
        for value in [None, '', '   ']:
            payload = self.payload(phone=value)
            if value is None:
                del payload['phone']
            response = self.client.patch('/api/account-profile/', payload, content_type='application/json')
            self.assertEqual(response.status_code, 400)
            self.assertIn('phone', response.json())
        self.user.refresh_from_db()
        self.assertEqual(self.user.management_revision, 0)
        self.assertEqual(self.user.contact_phone, '')
        self.assertFalse(AuditEvent.objects.filter(actor=self.user, action='account.profile.updated').exists())

    def test_invalid_contact_and_role_or_email_changes_are_rejected(self):
        for change in [{'phone':'abc'}, {'phone':'123456789'}, {'phone':'9'*15}, {'commune':'juanita'}, {'email':'otro@example.org'}, {'is_staff':True}, {'roles':['Administrador general']}, {'address':'a'*201}]:
            response=self.client.patch('/api/account-profile/',self.payload(**change),content_type='application/json')
            self.assertEqual(response.status_code,400,change)
        self.user.refresh_from_db()
        self.assertEqual(self.user.management_revision,0)
        self.assertFalse(self.user.is_staff)

    def test_obsolete_revision_does_not_overwrite_contact(self):
        self.assertEqual(self.client.patch('/api/account-profile/',self.payload(),content_type='application/json').status_code,200)
        self.assertEqual(self.client.patch('/api/account-profile/',self.payload(address='Cambio obsoleto'),content_type='application/json').status_code,409)
        self.user.refresh_from_db()
        self.assertEqual(self.user.contact_address,'Oficina comunitaria 12')

    def test_private_contact_requires_authentication_and_csrf(self):
        self.assertEqual(Client().get('/api/account-profile/').status_code,403)
        strict=Client(enforce_csrf_checks=True);strict.force_login(self.user)
        self.assertEqual(strict.patch('/api/account-profile/',self.payload(),content_type='application/json').status_code,403)
