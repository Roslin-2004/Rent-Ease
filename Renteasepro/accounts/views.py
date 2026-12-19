from django.shortcuts import render

# Create your views here.

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Q, Value
from django.db.models.functions import Concat
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token

from accounts.models import CustomUser
from accounts.permissions import IsSuperAdmin
from accounts.serializers import (
    RegisterSerializer,
    LoginSerializer,
    ProfileSerializer,
    ChangePasswordSerializer,
    AdminAssignPropertiesSerializer,
    AdminCreateSerializer,
    AdminDeactivateSerializer,
    AdminResetPasswordSerializer,
    AdminUpdateSerializer,
    admin_account_detail_data,
    admin_account_summary_data,
    generate_unique_username,
    split_full_name,
)
from properties.models import Property


# REGISTER API

class RegisterAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Registration successful',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# LOGIN API

class LoginAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LoginSerializer(data=request.data)

        if serializer.is_valid():

            username = serializer.validated_data['username']
            password = serializer.validated_data['password']

            user = authenticate(
                username=username,
                password=password
            )

            if user is not None:

                if not user.is_active:
                    return Response({
                        'message': 'Account is inactive'
                    }, status=status.HTTP_403_FORBIDDEN)

                token, created = Token.objects.get_or_create(user=user)

                return Response({
                    'message': 'Login successful',
                    'token': token.key,
                    'role': user.role
                }, status=status.HTTP_200_OK)

            return Response({
                'message': 'Invalid username or password'
            }, status=status.HTTP_401_UNAUTHORIZED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# PROFILE API

class ProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = ProfileSerializer(request.user)

        return Response(serializer.data)

    def patch(self, request):

        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Profile updated successfully',
                'data': serializer.data
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# CHANGE PASSWORD API

class ChangePasswordAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = ChangePasswordSerializer(data=request.data)

        if serializer.is_valid():

            user = request.user

            if not user.check_password(serializer.validated_data['old_password']):
                return Response({
                    'message': 'Old password is incorrect'
                }, status=status.HTTP_400_BAD_REQUEST)

            user.set_password(serializer.validated_data['new_password'])
            user.save()

            Token.objects.filter(user=user).delete()

            return Response({
                'message': 'Password changed successfully. Please login again.'
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# LOGOUT API

class LogoutAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        Token.objects.filter(user=request.user).delete()

        return Response({
            'message': 'Logout successful'
        })


# Uses master branch DRF TokenAuthentication:
# Authorization: Token <token>
# Authentication (login, logout, profile, change-password) lives in accounts/.


def error_response(message, status_code, errors=None):
    body = {
        'status': 'error',
        'message': message,
    }
    if errors is not None:
        body['errors'] = errors
    return Response(body, status=status_code)


class SuperAdminPagination(PageNumberPagination):

    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            'status': 'success',
            'count': self.page.paginator.count,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
        }, status=status.HTTP_200_OK)


def get_property_admin_or_none(admin_id):
    return CustomUser.objects.filter(
        id=admin_id,
        role='property_admin',
    ).first()


ALLOWED_ADMIN_ORDERINGS = {
    'last_login',
    '-last_login',
    'email',
    '-email',
    'first_name',
    '-first_name',
    'date_joined',
    '-date_joined',
}


class AdminAccountListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        queryset = CustomUser.objects.filter(
            role='property_admin'
        ).annotate(
            assigned_properties_count=Count('properties', distinct=True),
            full_name_concat=Concat('first_name', Value(' '), 'last_name'),
        )

        status_param = request.query_params.get('status')
        if status_param is not None:
            if status_param == 'active':
                queryset = queryset.filter(is_active=True)
            elif status_param == 'inactive':
                queryset = queryset.filter(is_active=False)
            else:
                return error_response(
                    "Invalid value for filter 'status'.",
                    status.HTTP_400_BAD_REQUEST,
                )

        property_id_param = request.query_params.get('property_id')
        if property_id_param is not None:
            if not property_id_param.isdigit() or int(property_id_param) < 1:
                return error_response(
                    "Invalid value for filter 'property_id'.",
                    status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(
                properties__id=int(property_id_param)
            ).distinct()

        search_param = request.query_params.get('search')
        if search_param:
            search = search_param.strip()
            if search:
                queryset = queryset.filter(
                    Q(first_name__icontains=search)
                    | Q(last_name__icontains=search)
                    | Q(full_name_concat__icontains=search)
                    | Q(email__icontains=search)
                )

        ordering_param = request.query_params.get('ordering', '-last_login')
        if ordering_param not in ALLOWED_ADMIN_ORDERINGS:
            return error_response(
                "Invalid value for 'ordering'.",
                status.HTTP_400_BAD_REQUEST,
            )
        queryset = queryset.order_by(ordering_param, 'id')

        page_param = request.query_params.get('page')
        if page_param is not None and (
            not page_param.isdigit() or int(page_param) < 1
        ):
            return error_response(
                "Invalid value for 'page'.",
                status.HTTP_400_BAD_REQUEST,
            )

        page_size_param = request.query_params.get('page_size')
        if page_size_param is not None and (
            not page_size_param.isdigit() or int(page_size_param) < 1
        ):
            return error_response(
                "Invalid value for 'page_size'.",
                status.HTTP_400_BAD_REQUEST,
            )

        paginator = SuperAdminPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        results = [admin_account_summary_data(admin) for admin in page]
        return paginator.get_paginated_response(results)

    def post(self, request):
        serializer = AdminCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        data = serializer.validated_data
        property_ids = data.get('property_ids', [])
        properties_qs = Property.objects.filter(id__in=property_ids)
        if property_ids and properties_qs.count() != len(property_ids):
            return error_response(
                'Property not found.',
                status.HTTP_404_NOT_FOUND,
            )

        first_name, last_name = split_full_name(data['full_name'])
        with transaction.atomic():
            admin = CustomUser.objects.create_user(
                username=generate_unique_username(data['email']),
                email=data['email'],
                password=data['password'],
                first_name=first_name,
                last_name=last_name,
                phone=data['phone'],
                role='property_admin',
                is_active=True,
            )
            if property_ids:
                properties_qs.update(property_admin=admin)

        return Response({
            'status': 'success',
            'message': 'Admin account created successfully',
            'data': admin_account_summary_data(
                admin,
                assigned_properties_count=len(property_ids),
            ),
        }, status=status.HTTP_201_CREATED)


class AdminAccountDetailAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )
        return Response({
            'status': 'success',
            'data': admin_account_detail_data(admin),
        }, status=status.HTTP_200_OK)

    def patch(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )

        serializer = AdminUpdateSerializer(
            data=request.data,
            context={'admin': admin},
        )
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        changes = serializer.validated_data
        update_fields = []

        if 'full_name' in changes:
            admin.first_name, admin.last_name = split_full_name(
                changes['full_name']
            )
            update_fields.extend(['first_name', 'last_name'])

        if 'email' in changes:
            admin.email = changes['email']
            update_fields.append('email')

        if 'phone' in changes:
            admin.phone = changes['phone']
            update_fields.append('phone')

        if update_fields:
            admin.save(update_fields=update_fields)

        return Response({
            'status': 'success',
            'message': 'Admin account updated successfully',
            'data': admin_account_summary_data(admin),
        }, status=status.HTTP_200_OK)


class AdminAssignPropertiesAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def put(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )

        serializer = AdminAssignPropertiesSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        property_ids = serializer.validated_data['property_ids']
        existing_ids = set(
            Property.objects.filter(id__in=property_ids).values_list('id', flat=True)
        )
        missing_ids = [pid for pid in property_ids if pid not in existing_ids]
        if missing_ids:
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                {
                    'property_ids': [
                        f'Property {pid} does not exist.' for pid in missing_ids
                    ]
                },
            )

        current_ids = set(admin.properties.values_list('id', flat=True))
        to_unassign = sorted(current_ids - set(property_ids))
        if to_unassign:
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                {
                    'property_ids': [
                        f'Cannot unassign properties {to_unassign} without '
                        'reassigning them to another admin.'
                    ]
                },
            )

        with transaction.atomic():
            if property_ids:
                Property.objects.filter(id__in=property_ids).update(
                    property_admin=admin
                )

        return Response({
            'status': 'success',
            'message': 'Properties assigned successfully',
            'data': {
                'admin_id': admin.id,
                'property_ids': property_ids,
            },
        }, status=status.HTTP_200_OK)


class AdminResetPasswordAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )

        if not admin.is_active:
            return error_response(
                'Admin account is deactivated. Reactivate it first.',
                status.HTTP_409_CONFLICT,
            )

        serializer = AdminResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        if not admin.email:
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                {'email': ['Admin account does not have an email address.']},
            )

        uid = urlsafe_base64_encode(force_bytes(admin.pk))
        reset_token = default_token_generator.make_token(admin)
        send_email = serializer.validated_data['send_email']

        if send_email:
            reset_url = request.build_absolute_uri(
                f'/api/auth/reset-password/?uid={uid}&token={reset_token}'
            )
            send_mail(
                subject='RentEase Password Reset Request',
                message=(
                    f'Hello {admin.first_name or admin.username},\n\n'
                    'A password reset was requested for your RentEase Property '
                    'Admin account.\n'
                    f'Use the following link to reset your password:\n{reset_url}\n'
                ),
                from_email=getattr(
                    settings,
                    'DEFAULT_FROM_EMAIL',
                    'noreply@rentease.com',
                ),
                recipient_list=[admin.email],
                fail_silently=False,
            )
            message = f'Password reset link sent to {admin.email}'
        else:
            message = f'Password reset initiated for {admin.email}'

        return Response({
            'status': 'success',
            'message': message,
        }, status=status.HTTP_200_OK)


class AdminDeactivateAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )

        if not admin.is_active:
            return error_response(
                'Admin account is already deactivated.',
                status.HTTP_409_CONFLICT,
            )

        serializer = AdminDeactivateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        reassign_to_id = serializer.validated_data.get('reassign_to_admin_id')
        managed_properties = Property.objects.filter(property_admin=admin)
        has_properties = managed_properties.exists()
        reassigned_to = None

        if has_properties:
            if reassign_to_id is None:
                return error_response(
                    'Admin manages properties; provide reassign_to_admin_id.',
                    status.HTTP_409_CONFLICT,
                )
            if reassign_to_id == admin.id:
                return error_response(
                    'Validation failed',
                    status.HTTP_400_BAD_REQUEST,
                    {
                        'reassign_to_admin_id': [
                            'Cannot reassign properties to the admin being deactivated.'
                        ]
                    },
                )
            target_admin = get_property_admin_or_none(reassign_to_id)
            if target_admin is None:
                return error_response(
                    'Target admin for reassignment not found.',
                    status.HTTP_404_NOT_FOUND,
                )
            if not target_admin.is_active:
                return error_response(
                    'Validation failed',
                    status.HTTP_400_BAD_REQUEST,
                    {'reassign_to_admin_id': ['Selected admin is inactive.']},
                )
            reassigned_to = target_admin.id

        with transaction.atomic():
            if has_properties:
                managed_properties.update(property_admin=target_admin)
            admin.is_active = False
            admin.save(update_fields=['is_active'])
            Token.objects.filter(user=admin).delete()

        return Response({
            'status': 'success',
            'message': 'Admin account deactivated',
            'data': {
                'admin_id': admin.id,
                'status': 'inactive',
                'properties_reassigned_to': reassigned_to,
            },
        }, status=status.HTTP_200_OK)


class AdminActivateAPIView(APIView):

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, admin_id):
        admin = get_property_admin_or_none(admin_id)
        if admin is None:
            return error_response(
                'Admin not found.',
                status.HTTP_404_NOT_FOUND,
            )

        if admin.is_active:
            return error_response(
                'Admin account is already active.',
                status.HTTP_409_CONFLICT,
            )

        admin.is_active = True
        admin.save(update_fields=['is_active'])

        return Response({
            'status': 'success',
            'message': 'Admin account activated',
            'data': {
                'admin_id': admin.id,
                'status': 'active',
            },
        }, status=status.HTTP_200_OK)
