from django.contrib.auth import authenticate
from django.utils import timezone

from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from accounts.models import CustomUser
from accounts.permissions import IsSuperAdmin
from superadmin.serializers import (
    SuperAdminLoginSerializer,
    SuperAdminProfileUpdateSerializer,
    split_full_name,
    superadmin_profile_data,
)


# Clients must send the DRF token as:
# Authorization: Token <access_token>
# This module does not issue JWT access/refresh token pairs.


def error_response(message, status_code, errors=None):
    body = {
        'status': 'error',
        'message': message,
    }
    if errors is not None:
        body['errors'] = errors
    return Response(body, status=status_code)


class SuperAdminLoginAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SuperAdminLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        matches = list(CustomUser.objects.filter(email__iexact=email))

        if len(matches) > 1:
            return error_response(
                'Multiple accounts are registered with this email address. '
                'Sign-in cannot choose an account safely.',
                status.HTTP_409_CONFLICT,
            )

        if not matches:
            return error_response(
                'Invalid email or password',
                status.HTTP_401_UNAUTHORIZED,
            )

        user = matches[0]
        # ModelBackend rejects inactive users inside authenticate().
        # Check the password first so an inactive Super Admin is 403,
        # while a wrong password stays 401.
        if not user.check_password(password):
            return error_response(
                'Invalid email or password',
                status.HTTP_401_UNAUTHORIZED,
            )

        if user.role != 'superadmin':
            return error_response(
                'This account is not authorized as Super Admin.',
                status.HTTP_403_FORBIDDEN,
            )

        if not user.is_active:
            return error_response(
                'This Super Admin account is inactive.',
                status.HTTP_403_FORBIDDEN,
            )

        authenticated = authenticate(
            username=user.username,
            password=password,
        )
        if authenticated is None:
            return error_response(
                'Invalid email or password',
                status.HTTP_401_UNAUTHORIZED,
            )

        authenticated.last_login = timezone.now()
        authenticated.save(update_fields=['last_login'])

        token, created = Token.objects.get_or_create(user=authenticated)

        return Response({
            'status': 'success',
            'message': 'Login successful',
            'access_token': token.key,
            'role': authenticated.role,
        }, status=status.HTTP_200_OK)


class SuperAdminLogoutAPIView(APIView):

    permission_classes = [IsSuperAdmin]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({
            'status': 'success',
            'message': 'Logged out successfully',
        }, status=status.HTTP_200_OK)


class SuperAdminProfileAPIView(APIView):

    permission_classes = [IsSuperAdmin]

    def get(self, request):
        return Response({
            'status': 'success',
            'data': superadmin_profile_data(request.user),
        }, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = SuperAdminProfileUpdateSerializer(
            data=request.data,
            context={'request': request},
        )
        if not serializer.is_valid():
            return error_response(
                'Validation failed',
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        user = request.user
        changes = serializer.validated_data
        update_fields = []

        if 'full_name' in changes:
            user.first_name, user.last_name = split_full_name(
                changes['full_name']
            )
            update_fields.extend(['first_name', 'last_name'])

        if 'phone' in changes:
            user.phone = changes['phone']
            update_fields.append('phone')

        password_changed = 'new_password' in changes
        if password_changed:
            user.set_password(changes['new_password'])
            update_fields.append('password')

        if update_fields:
            user.save(update_fields=update_fields)

        if password_changed:
            Token.objects.filter(user=user).delete()

        return Response({
            'status': 'success',
            'message': 'Profile updated successfully',
            'data': superadmin_profile_data(user),
        }, status=status.HTTP_200_OK)
