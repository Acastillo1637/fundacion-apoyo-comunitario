import json
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from .checks import production_readiness


class VercelConfigurationTests(SimpleTestCase):
    def configuration_process(self, storage):
        env = {**os.environ, 'DJANGO_DEBUG':'false', 'DEPLOYMENT_TARGET':'vercel', 'VERCEL':'1',
            'DATABASE_ENGINE':'postgresql', 'DOCUMENT_STORAGE_BACKEND':storage,
            'DJANGO_SECRET_KEY':'isolated-serverless-settings-test-only-never-deploy-this-value-9284'}
        return subprocess.run([sys.executable, '-c',
            'import json; from config.settings import DATABASES; print(json.dumps(DATABASES["default"]["OPTIONS"]["pool"]))'],
            cwd=settings.BASE_DIR, env=env, capture_output=True, text=True)

    def test_vercel_rejects_ephemeral_private_document_storage(self):
        process = self.configuration_process('filesystem')
        self.assertNotEqual(process.returncode, 0)
        self.assertIn('no puede usar el disco local', process.stderr)

    def test_vercel_uses_a_bounded_pool_without_minimum_idle_connections(self):
        process = self.configuration_process('supabase')
        self.assertEqual(process.returncode, 0)
        pool = json.loads(process.stdout)
        self.assertEqual(pool['min_size'], 0)
        self.assertEqual(pool['max_size'], 2)

    @override_settings(DEBUG=False, DOCUMENT_STORAGE_BACKEND='supabase',
        SUPABASE_URL='https://project-test.supabase.co', SUPABASE_PRIVATE_BUCKET='volunteer-documents',
        SUPABASE_SERVICE_ROLE_KEY='synthetic-test-only', CLAMAV_HOST='')
    def test_cloud_storage_does_not_remove_the_missing_antivirus_blocker(self):
        identifiers = {issue.id for issue in production_readiness(None)}
        self.assertIn('pro12.E004', identifiers)
        self.assertNotIn('pro12.E012', identifiers)
        with override_settings(SUPABASE_SERVICE_ROLE_KEY=''):
            self.assertIn('pro12.E012', {issue.id for issue in production_readiness(None)})
