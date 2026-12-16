
from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'superadmin'


class IsPropertyAdmin(BasePermission):

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'property_admin'


class IsResident(BasePermission):

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'resident'


class IsNonResident(BasePermission):

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'nonresident'
