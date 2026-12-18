
from django.test import TestCase
from rest_framework.test import APIClient
from accounts.models import CustomUser


class RegistrationSecurityTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/register/'

    def get_data(self, username, role):
        return {
            'username': username,
            'first_name': 'Test',
            'last_name': 'User',
            'email': f'{username}@example.com',
            'password': 'TestPass123!',
            'phone': '9876543210',
            'role': role
        }

    def test_superadmin_registration_is_rejected(self):
        response = self.client.post(
            self.url,
            self.get_data('test_superadmin', 'superadmin'),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('role', response.data)
        self.assertFalse(
            CustomUser.objects.filter(
                username='test_superadmin'
            ).exists()
        )

    def test_property_admin_registration_is_rejected(self):
        response = self.client.post(
            self.url,
            self.get_data('test_property_admin', 'property_admin'),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('role', response.data)
        self.assertFalse(
            CustomUser.objects.filter(
                username='test_property_admin'
            ).exists()
        )

    def test_resident_registration_is_allowed(self):
        response = self.client.post(
            self.url,
            self.get_data('test_resident', 'resident'),
            format='json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            CustomUser.objects.filter(
                username='test_resident',
                role='resident'
            ).exists()
        )

    def test_nonresident_registration_is_allowed(self):
        response = self.client.post(
            self.url,
            self.get_data('test_nonresident', 'nonresident'),
            format='json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            CustomUser.objects.filter(
                username='test_nonresident',
                role='nonresident'
            ).exists()
        )
