from unittest.mock import patch

from django.db import OperationalError
from django.test import Client, RequestFactory, TestCase

from .api_protection import ApiProtectionMiddleware, database_failure
from .models import RateBucket
from volunteers.tests import make_profile


class ApiProtectionTests(TestCase):
    def test_users_behind_same_ip_have_independent_api_budgets(self):
        a = make_profile('budget-a@example.org'); b = make_profile('budget-b@example.org')
        first, second = Client(), Client()
        first.force_login(a.user); second.force_login(b.user)
        for _ in range(30):
            self.assertEqual(first.get('/api/nonexistent/candidates/').status_code, 404)
        blocked = first.get('/api/nonexistent/candidates/')
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked['Retry-After'], '60')
        self.assertEqual(second.get('/api/nonexistent/candidates/').status_code, 404)
        self.assertEqual(RateBucket.objects.count(), 2)

    def test_login_budget_is_per_account_and_survives_ip_change(self):
        for index in range(10):
            self.assertEqual(self.client.post('/api/login/', {'email':'same@example.org'},
                content_type='application/json', REMOTE_ADDR=f'192.0.2.{index}').status_code, 400)
        self.assertEqual(self.client.post('/api/login/', {'email':' SAME@example.org '}, content_type='application/json').status_code, 429)
        self.assertEqual(self.client.post('/api/login/', {'email':'different@example.org'}, content_type='application/json').status_code, 400)

    def test_oversize_body_is_rejected_before_any_database_or_parser_access(self):
        request = RequestFactory().post('/api/profile/', '{}', content_type='application/json', CONTENT_LENGTH=str(1024*1024+1))
        middleware = ApiProtectionMiddleware(lambda r: None)
        with self.assertNumQueries(0):
            self.assertEqual(middleware.process_request(request).status_code, 413)

    def test_database_failure_is_sanitized_not_success_and_not_retried(self):
        with patch('accounts.views.limited', side_effect=OperationalError('password=private-secret-host')) as counter:
            response = self.client.get('/api/session/')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('private-secret', response.content.decode())
        self.assertEqual(counter.call_count, 1)

    def test_deadlock_is_a_conflict_without_exposing_sql(self):
        class Cause(Exception):
            sqlstate = '40P01'
        error = OperationalError('private SQL'); error.__cause__ = Cause()
        self.assertEqual(database_failure(error)[:2], (409, 'concurrent_conflict'))
