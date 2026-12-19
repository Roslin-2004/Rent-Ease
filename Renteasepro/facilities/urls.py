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

from facilities.views import (
    PropertyFacilityListCreateAPIView,
    FacilityDeleteAPIView
)


urlpatterns = [

    # List and Add Facilities
    path('<int:property_id>/facilities/',PropertyFacilityListCreateAPIView.as_view(),name='property-facility-list-create'),

    # Delete Facility
    path('facilities/<int:facility_id>/',FacilityDeleteAPIView.as_view(),name='facility-delete'),
]



