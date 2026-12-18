from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


User = get_user_model()


class SuperAdminAPITests(APITestCase):

    password = 'Super@12345'

    def create_user(
        self,
        username,
        role,
        email=None,
        password=None,
        is_active=True,
        phone='9999999999',
        first_name='Platform',
        last_name='Owner',
    ):
        return User.objects.create_user(
            username=username,
            email=email or f'{username}@rentease.com',
            password=password or self.password,
            phone=phone,
            role=role,
            first_name=first_name,
            last_name=last_name,
            is_active=is_active,
        )

    def login(self, email, password=None):
        return self.client.post(
            '/api/superadmin/login/',
            {
                'email': email,
                'password': self.password if password is None else password,
            },
            format='json',
        )

    def test_superadmin_login_returns_drf_token(self):
        user = self.create_user('owner', 'superadmin', email='owner@rentease.com')

        response = self.login('owner@rentease.com')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'success')
        self.assertEqual(response.data['role'], 'superadmin')
        self.assertNotIn('refresh_token', response.data)
        token = Token.objects.get(user=user)
        self.assertEqual(response.data['access_token'], token.key)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {response.data["access_token"]}'
        )
        profile = self.client.get('/api/superadmin/profile/')
        self.assertEqual(profile.status_code, 200)

    def test_incorrect_credentials_return_401(self):
        self.create_user('owner', 'superadmin', email='owner@rentease.com')

        wrong_password = self.login('owner@rentease.com', password='wrong-password')
        unknown_email = self.login('missing@rentease.com')

        self.assertEqual(wrong_password.status_code, 401)
        self.assertEqual(wrong_password.data['message'], 'Invalid email or password')
        self.assertEqual(unknown_email.status_code, 401)
        self.assertEqual(Token.objects.count(), 0)

    def test_property_admin_cannot_use_superadmin_login(self):
        self.create_user(
            'padmin',
            'property_admin',
            email='padmin@rentease.com',
            first_name='Meera',
            last_name='Nair',
        )

        response = self.login('padmin@rentease.com')

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['status'], 'error')
        self.assertNotIn('access_token', response.data)
        self.assertEqual(Token.objects.count(), 0)

    def test_inactive_superadmin_cannot_log_in(self):
        self.create_user(
            'owner',
            'superadmin',
            email='owner@rentease.com',
            is_active=False,
        )

        response = self.login('owner@rentease.com')

        self.assertEqual(response.status_code, 403)
        self.assertIn('inactive', response.data['message'].lower())
        self.assertEqual(Token.objects.count(), 0)

    def test_duplicate_email_rejects_login(self):
        self.create_user('owner', 'superadmin', email='shared@rentease.com')
        self.create_user(
            'other',
            'property_admin',
            email='Shared@rentease.com',
            first_name='Other',
            last_name='User',
        )

        response = self.login('shared@rentease.com')

        self.assertEqual(response.status_code, 409)
        self.assertIn('Multiple accounts', response.data['message'])
        self.assertEqual(Token.objects.count(), 0)

    def test_unauthenticated_requests_are_rejected(self):
        profile = self.client.get('/api/superadmin/profile/')
        logout = self.client.post('/api/superadmin/logout/')

        self.assertEqual(profile.status_code, 401)
        self.assertEqual(logout.status_code, 401)

    def test_non_superadmin_cannot_access_protected_endpoints(self):
        self.create_user(
            'padmin',
            'property_admin',
            email='padmin@rentease.com',
            first_name='Meera',
            last_name='Nair',
        )
        login = self.client.post(
            '/api/login/',
            {'username': 'padmin', 'password': self.password},
            format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {login.data["token"]}')

        profile = self.client.get('/api/superadmin/profile/')
        update = self.client.patch(
            '/api/superadmin/profile/',
            {'phone': '8888888888'},
            format='json',
        )
        logout = self.client.post('/api/superadmin/logout/')
        own_profile = self.client.get('/api/profile/')

        self.assertEqual(profile.status_code, 403)
        self.assertEqual(update.status_code, 403)
        self.assertEqual(logout.status_code, 403)
        self.assertEqual(own_profile.status_code, 200)
        self.assertEqual(Token.objects.filter(user__username='padmin').count(), 1)

    def test_superadmin_can_retrieve_and_update_profile(self):
        self.create_user(
            'owner',
            'superadmin',
            email='owner@rentease.com',
            phone='1111111111',
        )
        login = self.login('owner@rentease.com')
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {login.data["access_token"]}'
        )

        profile = self.client.get('/api/superadmin/profile/')
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data['data']['full_name'], 'Platform Owner')
        self.assertEqual(profile.data['data']['email'], 'owner@rentease.com')
        self.assertEqual(profile.data['data']['role'], 'superadmin')
        self.assertEqual(profile.data['data']['phone'], '1111111111')
        self.assertIsNotNone(profile.data['data']['last_login'])

        updated = self.client.patch(
            '/api/superadmin/profile/',
            {'full_name': 'Platform Owner Two', 'phone': '2222222222'},
            format='json',
        )

        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data['data']['full_name'], 'Platform Owner Two')
        self.assertEqual(updated.data['data']['phone'], '2222222222')
        self.assertEqual(updated.data['data']['role'], 'superadmin')

    def test_password_change_checks_old_password_and_invalidates_token(self):
        self.create_user('owner', 'superadmin', email='owner@rentease.com')
        login = self.login('owner@rentease.com')
        token = login.data['access_token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')

        rejected = self.client.patch(
            '/api/superadmin/profile/',
            {
                'old_password': 'not-the-password',
                'new_password': 'N3w#Secret2026',
            },
            format='json',
        )
        self.assertEqual(rejected.status_code, 400)
        self.assertEqual(
            rejected.data['errors']['old_password'],
            ['Old password is incorrect.'],
        )
        self.assertEqual(self.client.get('/api/superadmin/profile/').status_code, 200)

        changed = self.client.patch(
            '/api/superadmin/profile/',
            {
                'old_password': self.password,
                'new_password': 'N3w#Secret2026',
            },
            format='json',
        )
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(Token.objects.filter(key=token).count(), 0)
        self.assertEqual(self.client.get('/api/superadmin/profile/').status_code, 401)

        self.client.credentials()
        old_login = self.login('owner@rentease.com', password=self.password)
        new_login = self.login('owner@rentease.com', password='N3w#Secret2026')
        self.assertEqual(old_login.status_code, 401)
        self.assertEqual(new_login.status_code, 200)
        self.assertNotEqual(new_login.data['access_token'], token)

    def test_existing_login_and_property_room_endpoints_still_work(self):
        admin = self.create_user(
            'padmin',
            'property_admin',
            email='padmin@rentease.com',
            first_name='Meera',
            last_name='Nair',
        )
        login = self.client.post(
            '/api/login/',
            {'username': 'padmin', 'password': self.password},
            format='json',
        )

        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data['message'], 'Login successful')
        self.assertEqual(login.data['role'], 'property_admin')
        self.assertIn('token', login.data)
        self.assertNotIn('access_token', login.data)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {login.data["token"]}'
        )
        created = self.client.post(
            '/api/admin/properties/',
            {
                'name': 'Sunrise Residency',
                'property_type': 'apartment',
                'address_line': 'Canal Road, Aluva',
                'city': 'Kochi',
                'state': 'Kerala',
                'pincode': '683101',
                'total_rooms': 24,
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['data']['name'], 'Sunrise Residency')

        listed = self.client.get('/api/admin/properties/')
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.data[0]['id'], created.data['data']['id'])

        room = self.client.post(
            '/api/admin/rooms/',
            {
                'property': created.data['data']['id'],
                'room_number': 'B-204',
                'room_type': 'double',
                'floor_number': 2,
                'rent_amount': '18000.00',
                'capacity': 2,
                'available_beds': 1,
            },
            format='json',
        )
        self.assertEqual(room.status_code, 201)
        self.assertEqual(room.data['data']['room_number'], 'B-204')
        self.assertEqual(admin.properties.count(), 1)
