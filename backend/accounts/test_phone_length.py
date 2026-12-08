from django.test import SimpleTestCase

from accounts.serializers import ProfileSerializer
from activities.contacts import PreferenceSerializer


class PhoneLengthTests(SimpleTestCase):
    def test_profile_phone_limit_includes_plus(self):
        for phone, expected in [('+56912345678', True), ('912345678', True), ('+12125550199', False), ('+569123456789', False), ('', False), ('91234567', False), ('9123456789', False), ('9a12345678', False), ('9 12345678', False), ('56912345678', True)]:
            with self.subTest(phone=phone):
                serializer = ProfileSerializer(data={
                    'first_name': 'Ana', 'last_name': 'Pérez',
                    'phone': phone, 'commune': 'Maipú',
                })
                self.assertEqual(serializer.is_valid(), expected, serializer.errors)

    def test_preferences_cannot_bypass_profile_phone_limit(self):
        for phone, expected in [('+56912345678', True), ('+569123456789', False)]:
            with self.subTest(phone=phone):
                serializer = PreferenceSerializer(data={'phone': phone, 'whatsapp': True, 'revision': 0})
                self.assertEqual(serializer.is_valid(), expected, serializer.errors)

    def test_preferences_require_whatsapp_and_normalize_chilean_mobile(self):
        serializer = PreferenceSerializer(data={'phone': '912345678', 'whatsapp': True, 'revision': 0})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['phone'], '+56912345678')
        serializer = PreferenceSerializer(data={'phone': '912345678', 'whatsapp': False, 'revision': 0})
        self.assertFalse(serializer.is_valid())
        self.assertIn('whatsapp', serializer.errors)


class RegionCatalogueTests(SimpleTestCase):
    def test_regions_partition_existing_catalogue(self):
        from accounts.communes import COMMUNES, REGIONS, catalogue
        from rest_framework.test import APIRequestFactory
        communes = [name for region in REGIONS for name in region['communes']]
        self.assertEqual(len(REGIONS), 16)
        self.assertEqual(len(communes), len(set(communes)))
        self.assertEqual(set(communes), set(COMMUNES))
        self.assertIn('Renca', next(r['communes'] for r in REGIONS if r['code'] == '13'))
        self.assertIn('Chillán', next(r['communes'] for r in REGIONS if r['code'] == '16'))
        response = catalogue(APIRequestFactory().get('/api/communes/?regions=1'))
        self.assertEqual(response.data['regions'], REGIONS)


class RequesterPhoneTests(SimpleTestCase):
    def test_requester_national_phone_and_storage_format(self):
        from accounts.serializers import RegistrationSerializer
        for kind in ['person', 'company', 'institution']:
            for phone, valid in [('912345678', True), ('221234567', True), ('+56912345678', True), ('91234567', False), ('9123456789', False), ('9abc12345', False), ('9 12345678', False), ('', False)]:
                with self.subTest(kind=kind, phone=phone):
                    serializer = RegistrationSerializer(data={'account_type':'requester', 'requester_type':kind,
                        'organization':'Entidad', 'authorized_representative':True, 'phone':phone,
                        'first_name':'Ana', 'last_name':'Pérez', 'email':'registro@example.org',
                        'password':'Long-example-password-998!', 'adult':True, 'privacy':True})
                    self.assertEqual(serializer.is_valid(), valid, serializer.errors)
                    if valid:
                        self.assertEqual(serializer.validated_data['phone'], '+56' + phone[-9:])
                    else:
                        self.assertIn('phone', serializer.errors)
