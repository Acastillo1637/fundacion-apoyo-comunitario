from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import base_user
from django.contrib.auth.hashers import make_password
from django.db import connection, transaction
from django.test import TransactionTestCase

from .backends import OptimizedModelBackend
from .models import User


@skipUnless(connection.vendor == 'postgresql', 'Requiere pool PostgreSQL real')
class PasswordConnectionTests(TransactionTestCase):
    def setUp(self):
        self.password = 'Eva3-local-password-only-882!'
        self.user = User.objects.create_user('password-pool@example.org', password=self.password)

    def test_password_hash_does_not_hold_pooled_connection(self):
        verify = base_user.check_password
        def inspect(*args, **kwargs):
            self.assertIsNone(connection.connection)
            return verify(*args, **kwargs)
        with patch('django.contrib.auth.base_user.check_password', side_effect=inspect):
            user = OptimizedModelBackend().authenticate(None, username=self.user.email, password=self.password)
        self.assertEqual(user.pk, self.user.pk)

    def test_sensitive_atomic_verification_never_releases_its_lock(self):
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=self.user.pk)
            borrowed = connection.connection
            self.assertTrue(user.check_password(self.password))
            self.assertIs(connection.connection, borrowed)
            self.assertTrue(connection.in_atomic_block)

    def test_dummy_hash_for_unknown_account_does_not_hold_connection(self):
        create_hash = base_user.make_password
        User.objects.exists()  # Borrow a connection as the failed lookup does.
        def inspect(*args, **kwargs):
            self.assertIsNone(connection.connection)
            return create_hash(*args, **kwargs)
        with patch('django.contrib.auth.base_user.make_password', side_effect=inspect):
            User().set_password(self.password)

    def test_manually_managed_transaction_keeps_its_connection(self):
        transaction.set_autocommit(False)
        try:
            user = User.objects.select_for_update().get(pk=self.user.pk)
            borrowed = connection.connection
            self.assertTrue(user.check_password(self.password))
            self.assertIs(connection.connection, borrowed)
        finally:
            connection.rollback()
            transaction.set_autocommit(True)

    def test_password_changed_during_hash_cannot_authenticate_stale_user(self):
        verify = base_user.check_password
        replacement = make_password('Another-local-password-293!')
        def change(*args, **kwargs):
            valid = verify(*args, **kwargs)
            User.objects.filter(pk=self.user.pk).update(password=replacement)
            return valid
        with patch('django.contrib.auth.base_user.check_password', side_effect=change):
            result = OptimizedModelBackend().authenticate(None, username=self.user.email, password=self.password)
        self.assertIsNone(result)
        self.user.refresh_from_db()
        self.assertEqual(self.user.password, replacement)
