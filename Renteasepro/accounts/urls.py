"""
URL configuration for Renteasepro project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path

from accounts.views import (
    RegisterAPIView,
    LoginAPIView,
    ProfileAPIView,
    ChangePasswordAPIView,
    LogoutAPIView,
    AdminAccountListCreateAPIView,
    AdminAccountDetailAPIView,
    AdminAssignPropertiesAPIView,
    AdminResetPasswordAPIView,
    AdminDeactivateAPIView,
    AdminActivateAPIView,
)

urlpatterns = [

    path('register/', RegisterAPIView.as_view()),

    path('login/', LoginAPIView.as_view()),

    path('profile/', ProfileAPIView.as_view()),

    path('change-password/', ChangePasswordAPIView.as_view()),

    path('logout/', LogoutAPIView.as_view()),

    # Super Admin - Property & Rental Admin Account Management (B.3 & B.4)
    path('superadmin/admins/', AdminAccountListCreateAPIView.as_view(), name='superadmin-admin-list-create'),
    path('superadmin/admins/<int:admin_id>/', AdminAccountDetailAPIView.as_view(), name='superadmin-admin-detail'),
    path('superadmin/admins/<int:admin_id>/properties/', AdminAssignPropertiesAPIView.as_view(), name='superadmin-admin-properties'),
    path('superadmin/admins/<int:admin_id>/reset-password/', AdminResetPasswordAPIView.as_view(), name='superadmin-admin-reset-password'),
    path('superadmin/admins/<int:admin_id>/deactivate/', AdminDeactivateAPIView.as_view(), name='superadmin-admin-deactivate'),
    path('superadmin/admins/<int:admin_id>/activate/', AdminActivateAPIView.as_view(), name='superadmin-admin-activate'),
]
