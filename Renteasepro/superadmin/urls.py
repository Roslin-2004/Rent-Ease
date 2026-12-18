from django.urls import path

from superadmin.views import (
    SuperAdminLoginAPIView,
    SuperAdminLogoutAPIView,
    SuperAdminProfileAPIView,
)

urlpatterns = [
    path('login/', SuperAdminLoginAPIView.as_view(), name='superadmin-login'),
    path('logout/', SuperAdminLogoutAPIView.as_view(), name='superadmin-logout'),
    path('profile/', SuperAdminProfileAPIView.as_view(), name='superadmin-profile'),
]
