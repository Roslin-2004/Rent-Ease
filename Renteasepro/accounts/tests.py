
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


from django.contrib.auth import get_user_model
from django.core import mail
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from properties.models import Property


User = get_user_model()


class SuperAdminIntegrationTests(APITestCase):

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

    def test_duplicate_auth_routes_are_removed(self):
        self.assertEqual(self.client.post('/api/superadmin/login/', {}).status_code, 404)
        self.assertEqual(self.client.post('/api/superadmin/logout/').status_code, 404)
        self.assertEqual(self.client.get('/api/superadmin/profile/').status_code, 404)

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


class SuperAdminAccountManagementTests(APITestCase):

    password = 'Super@12345'

    def setUp(self):
        self.superadmin = self.create_user(
            'superowner',
            'superadmin',
            email='superowner@rentease.com',
            first_name='Platform',
            last_name='Owner',
        )
        self.admin1 = self.create_user(
            'meera_nair',
            'property_admin',
            email='meera.nair@example.com',
            phone='+919847000111',
            first_name='Meera',
            last_name='Nair',
        )
        self.admin2 = self.create_user(
            'rajesh_pillai',
            'property_admin',
            email='rajesh.pillai@example.com',
            phone='+919847000222',
            first_name='Rajesh',
            last_name='Pillai',
        )
        self.inactive_admin = self.create_user(
            'inactive_admin',
            'property_admin',
            email='inactive@example.com',
            phone='+919847000333',
            first_name='Anil',
            last_name='Kumar',
            is_active=False,
        )
        self.resident = self.create_user(
            'res_user',
            'resident',
            email='resident@example.com',
            first_name='Anjali',
            last_name='Menon',
        )
        self.prop1 = Property.objects.create(
            property_admin=self.admin1,
            name='Sunrise Residency',
            property_type='apartment',
            address_line='Canal Road, Aluva',
            city='Kochi',
            state='Kerala',
            pincode='683101',
            total_rooms=24,
        )
        self.prop2 = Property.objects.create(
            property_admin=self.admin2,
            name='Lakeview Hostel',
            property_type='hostel',
            address_line='Marine Drive',
            city='Kochi',
            state='Kerala',
            pincode='682011',
            total_rooms=16,
        )
        self.sa_token = Token.objects.create(user=self.superadmin)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.sa_token.key}')

    def create_user(
        self,
        username,
        role,
        email=None,
        password=None,
        is_active=True,
        phone='9999999999',
        first_name='Test',
        last_name='User',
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

    def test_unauthenticated_requests_rejected_for_all_admin_endpoints(self):
        self.client.credentials()
        aid = self.admin1.id
        responses = [
            self.client.get('/api/superadmin/admins/'),
            self.client.post('/api/superadmin/admins/', {}, format='json'),
            self.client.get(f'/api/superadmin/admins/{aid}/'),
            self.client.patch(f'/api/superadmin/admins/{aid}/', {}, format='json'),
            self.client.put(f'/api/superadmin/admins/{aid}/properties/', {}, format='json'),
            self.client.post(f'/api/superadmin/admins/{aid}/reset-password/', {}, format='json'),
            self.client.post(f'/api/superadmin/admins/{aid}/deactivate/', {}, format='json'),
            self.client.post(f'/api/superadmin/admins/{aid}/activate/', {}, format='json'),
        ]
        for resp in responses:
            self.assertEqual(resp.status_code, 401)

    def test_non_superadmin_roles_forbidden_for_all_admin_endpoints(self):
        aid = self.admin1.id
        for user in [self.admin1, self.resident]:
            token, _ = Token.objects.get_or_create(user=user)
            self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
            responses = [
                self.client.get('/api/superadmin/admins/'),
                self.client.post('/api/superadmin/admins/', {}, format='json'),
                self.client.get(f'/api/superadmin/admins/{aid}/'),
                self.client.patch(f'/api/superadmin/admins/{aid}/', {}, format='json'),
                self.client.put(f'/api/superadmin/admins/{aid}/properties/', {}, format='json'),
                self.client.post(f'/api/superadmin/admins/{aid}/reset-password/', {}, format='json'),
                self.client.post(f'/api/superadmin/admins/{aid}/deactivate/', {}, format='json'),
                self.client.post(f'/api/superadmin/admins/{aid}/activate/', {}, format='json'),
            ]
            for resp in responses:
                self.assertEqual(resp.status_code, 403)

    def test_list_admins_pagination_filters_search_and_ordering(self):
        resp = self.client.get('/api/superadmin/admins/?page=1&page_size=2')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['status'], 'success')
        self.assertEqual(resp.data['count'], 3)
        self.assertEqual(len(resp.data['results']), 2)
        self.assertIsNotNone(resp.data['next'])
        self.assertIsNone(resp.data['previous'])

        active = self.client.get('/api/superadmin/admins/?status=active')
        self.assertEqual(active.status_code, 200)
        self.assertEqual(active.data['count'], 2)

        inactive = self.client.get('/api/superadmin/admins/?status=inactive')
        self.assertEqual(inactive.status_code, 200)
        self.assertEqual(inactive.data['count'], 1)
        self.assertEqual(inactive.data['results'][0]['admin_id'], self.inactive_admin.id)

        by_prop = self.client.get(f'/api/superadmin/admins/?property_id={self.prop1.id}')
        self.assertEqual(by_prop.status_code, 200)
        self.assertEqual(by_prop.data['count'], 1)
        self.assertEqual(by_prop.data['results'][0]['admin_id'], self.admin1.id)
        self.assertEqual(by_prop.data['results'][0]['assigned_properties_count'], 1)

        search_full = self.client.get('/api/superadmin/admins/?search=Meera%20Nair')
        self.assertEqual(search_full.status_code, 200)
        self.assertEqual(search_full.data['count'], 1)

        search_email = self.client.get('/api/superadmin/admins/?search=rajesh.pillai')
        self.assertEqual(search_email.status_code, 200)
        self.assertEqual(search_email.data['count'], 1)

        ordered = self.client.get('/api/superadmin/admins/?ordering=first_name')
        self.assertEqual(ordered.status_code, 200)
        names = [item['full_name'] for item in ordered.data['results']]
        self.assertEqual(names, ['Anil Kumar', 'Meera Nair', 'Rajesh Pillai'])

        bad_status = self.client.get('/api/superadmin/admins/?status=unknown')
        self.assertEqual(bad_status.status_code, 400)
        self.assertEqual(bad_status.data['message'], "Invalid value for filter 'status'.")

        bad_prop = self.client.get('/api/superadmin/admins/?property_id=abc')
        self.assertEqual(bad_prop.status_code, 400)

        bad_order = self.client.get('/api/superadmin/admins/?ordering=password')
        self.assertEqual(bad_order.status_code, 400)

        bad_page_size = self.client.get('/api/superadmin/admins/?page_size=0')
        self.assertEqual(bad_page_size.status_code, 400)

    def test_create_admin_with_and_without_properties_and_validations(self):
        created = self.client.post(
            '/api/superadmin/admins/',
            {
                'full_name': 'Divya Thomas',
                'email': 'divya.thomas@example.com',
                'phone': '+919847000444',
                'password': 'Temp@2026Pass',
                'property_ids': [self.prop1.id],
            },
            format='json',
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['status'], 'success')
        self.assertEqual(created.data['message'], 'Admin account created successfully')
        data = created.data['data']
        self.assertEqual(data['full_name'], 'Divya Thomas')
        self.assertEqual(data['status'], 'active')
        self.assertEqual(data['assigned_properties_count'], 1)
        self.prop1.refresh_from_db()
        self.assertEqual(self.prop1.property_admin_id, data['admin_id'])

        # Duplicate username local-part with different domain still succeeds
        second = self.client.post(
            '/api/superadmin/admins/',
            {
                'full_name': 'Divya Two',
                'email': 'divya.thomas@other.com',
                'phone': '9847000555',
                'password': 'Temp@2026Pass',
            },
            format='json',
        )
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.data['data']['assigned_properties_count'], 0)

        # Duplicate email & short password & bad phone
        bad = self.client.post(
            '/api/superadmin/admins/',
            {
                'full_name': 'Dup Admin',
                'email': 'MEERA.NAIR@example.com',
                'phone': 'not-a-phone',
                'password': 'short',
            },
            format='json',
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn('email', bad.data['errors'])
        self.assertIn('phone', bad.data['errors'])
        self.assertIn('password', bad.data['errors'])

        # Missing property returns 404
        missing_prop = self.client.post(
            '/api/superadmin/admins/',
            {
                'full_name': 'No Prop',
                'email': 'noprop@example.com',
                'phone': '+919847000666',
                'password': 'Temp@2026Pass',
                'property_ids': [9999],
            },
            format='json',
        )
        self.assertEqual(missing_prop.status_code, 404)
        self.assertEqual(missing_prop.data['message'], 'Property not found.')

        # Newly created admin can log in via existing /api/login/
        new_user = User.objects.get(id=data['admin_id'])
        self.client.credentials()
        login_resp = self.client.post(
            '/api/login/',
            {'username': new_user.username, 'password': 'Temp@2026Pass'},
            format='json',
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertEqual(login_resp.data['role'], 'property_admin')

    def test_retrieve_and_update_admin(self):
        detail = self.client.get(f'/api/superadmin/admins/{self.admin1.id}/')
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data['status'], 'success')
        d = detail.data['data']
        self.assertEqual(d['admin_id'], self.admin1.id)
        self.assertEqual(d['full_name'], 'Meera Nair')
        self.assertEqual(d['assigned_properties_count'], 1)
        self.assertEqual(
            d['assigned_properties'],
            [{'property_id': self.prop1.id, 'name': 'Sunrise Residency'}],
        )
        self.assertIn('created_at', d)

        # Resident ID or missing ID returns 404
        self.assertEqual(
            self.client.get(f'/api/superadmin/admins/{self.resident.id}/').status_code,
            404,
        )
        self.assertEqual(
            self.client.get('/api/superadmin/admins/9999/').status_code,
            404,
        )

        # Update valid fields (including keeping own email)
        updated = self.client.patch(
            f'/api/superadmin/admins/{self.admin1.id}/',
            {
                'full_name': 'Meera K. Nair',
                'phone': '+919847000999',
                'email': 'meera.nair@example.com',
            },
            format='json',
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data['data']['full_name'], 'Meera K. Nair')
        self.assertEqual(updated.data['data']['phone'], '+919847000999')

        # Duplicate email owned by another user fails
        dup_email = self.client.patch(
            f'/api/superadmin/admins/{self.admin1.id}/',
            {'email': 'rajesh.pillai@example.com'},
            format='json',
        )
        self.assertEqual(dup_email.status_code, 400)
        self.assertIn('email', dup_email.data['errors'])

        # Invalid phone fails
        bad_phone = self.client.patch(
            f'/api/superadmin/admins/{self.admin1.id}/',
            {'phone': 'abc'},
            format='json',
        )
        self.assertEqual(bad_phone.status_code, 400)
        self.assertIn('phone', bad_phone.data['errors'])

    def test_assign_properties_to_admin(self):
        # Assign prop2 in addition to prop1 (with duplicate ID in payload)
        resp = self.client.put(
            f'/api/superadmin/admins/{self.admin1.id}/properties/',
            {'property_ids': [self.prop1.id, self.prop2.id, self.prop2.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['message'], 'Properties assigned successfully')
        self.assertEqual(resp.data['data']['property_ids'], [self.prop1.id, self.prop2.id])
        self.prop2.refresh_from_db()
        self.assertEqual(self.prop2.property_admin_id, self.admin1.id)

        # Trying to drop an assigned property without reassigning returns 400
        drop = self.client.put(
            f'/api/superadmin/admins/{self.admin1.id}/properties/',
            {'property_ids': [self.prop1.id]},
            format='json',
        )
        self.assertEqual(drop.status_code, 400)
        self.assertIn('property_ids', drop.data['errors'])

        # Nonexistent property returns 400 with exact message
        missing = self.client.put(
            f'/api/superadmin/admins/{self.admin1.id}/properties/',
            {'property_ids': [self.prop1.id, self.prop2.id, 999]},
            format='json',
        )
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(
            missing.data['errors']['property_ids'],
            ['Property 999 does not exist.'],
        )

        # Nonexistent admin returns 404
        not_found = self.client.put(
            '/api/superadmin/admins/9999/properties/',
            {'property_ids': [self.prop1.id]},
            format='json',
        )
        self.assertEqual(not_found.status_code, 404)

    def test_reset_admin_password(self):
        mail.outbox.clear()
        resp = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/reset-password/',
            {'send_email': True},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.data['message'],
            f'Password reset link sent to {self.admin1.email}',
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.admin1.email])
        self.assertIn('/api/auth/reset-password/?uid=', mail.outbox[0].body)

        no_email = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/reset-password/',
            {'send_email': False},
            format='json',
        )
        self.assertEqual(no_email.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        inactive = self.client.post(
            f'/api/superadmin/admins/{self.inactive_admin.id}/reset-password/',
            {'send_email': True},
            format='json',
        )
        self.assertEqual(inactive.status_code, 409)
        self.assertEqual(
            inactive.data['message'],
            'Admin account is deactivated. Reactivate it first.',
        )

        missing = self.client.post(
            '/api/superadmin/admins/9999/reset-password/',
            {'send_email': True},
            format='json',
        )
        self.assertEqual(missing.status_code, 404)

    def test_deactivate_and_reactivate_admin(self):
        admin_token = Token.objects.create(user=self.admin1)

        # Cannot deactivate while managing properties without reassign_to_admin_id
        conflict = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {'reason': 'Leaving'},
            format='json',
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(
            conflict.data['message'],
            'Admin manages properties; provide reassign_to_admin_id.',
        )

        # Cannot reassign to self
        self_reassign = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {'reassign_to_admin_id': self.admin1.id},
            format='json',
        )
        self.assertEqual(self_reassign.status_code, 400)

        # Cannot reassign to inactive admin
        inactive_target = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {'reassign_to_admin_id': self.inactive_admin.id},
            format='json',
        )
        self.assertEqual(inactive_target.status_code, 400)

        # Cannot reassign to nonexistent admin
        missing_target = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {'reassign_to_admin_id': 9999},
            format='json',
        )
        self.assertEqual(missing_target.status_code, 404)

        # Valid deactivation with reassignment
        deactivated = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {'reason': 'Left the organization', 'reassign_to_admin_id': self.admin2.id},
            format='json',
        )
        self.assertEqual(deactivated.status_code, 200)
        self.assertEqual(deactivated.data['data']['status'], 'inactive')
        self.assertEqual(
            deactivated.data['data']['properties_reassigned_to'],
            self.admin2.id,
        )
        self.admin1.refresh_from_db()
        self.prop1.refresh_from_db()
        self.assertFalse(self.admin1.is_active)
        self.assertEqual(self.prop1.property_admin_id, self.admin2.id)
        self.assertFalse(Token.objects.filter(key=admin_token.key).exists())

        # Already deactivated returns 409
        again = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {},
            format='json',
        )
        self.assertEqual(again.status_code, 409)

        # Deactivated admin cannot log in
        self.client.credentials()
        blocked_login = self.client.post(
            '/api/login/',
            {'username': self.admin1.username, 'password': self.password},
            format='json',
        )
        self.assertEqual(blocked_login.status_code, 401)

        # Reactivate admin
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.sa_token.key}')
        reactivated = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/activate/',
            {},
            format='json',
        )
        self.assertEqual(reactivated.status_code, 200)
        self.assertEqual(reactivated.data['data']['status'], 'active')
        self.admin1.refresh_from_db()
        self.assertTrue(self.admin1.is_active)

        # Already active returns 409
        already_active = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/activate/',
            {},
            format='json',
        )
        self.assertEqual(already_active.status_code, 409)

        # Deactivate admin without properties succeeds with null reassignment
        self.assertEqual(self.admin1.properties.count(), 0)
        no_props = self.client.post(
            f'/api/superadmin/admins/{self.admin1.id}/deactivate/',
            {},
            format='json',
        )
        self.assertEqual(no_props.status_code, 200)
        self.assertIsNone(no_props.data['data']['properties_reassigned_to'])

        # Missing admin returns 404
        self.assertEqual(
            self.client.post('/api/superadmin/admins/9999/activate/', {}, format='json').status_code,
            404,
        )
