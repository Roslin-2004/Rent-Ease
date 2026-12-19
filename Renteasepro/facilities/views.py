from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from properties.models import Property
from facilities.permissions import IsPropertyAdmin, CanViewFacility

from facilities.models import Facility
from facilities.serializers import FacilitySerializer


# ==========================================
# LIST AND CREATE FACILITIES
# GET  - List facilities of a property
# POST - Add facility to a property
# ==========================================

class PropertyFacilityListCreateAPIView(APIView):

    # PERMISSIONS
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CanViewFacility()]
        return [IsPropertyAdmin()]

    # GET FACILITIES
    def get(self, request, property_id):
        property_obj = get_object_or_404(Property, id=property_id)
        if request.user.role == 'property_admin' and property_obj.property_admin != request.user:
            return Response({'status': 'error', 'message': 'Permission denied'},status=status.HTTP_403_FORBIDDEN)
        facilities = Facility.objects.filter(property=property_obj)
        serializer = FacilitySerializer(facilities, many=True)
        return Response({'status': 'success','message': 'Facilities retrieved successfully','data': serializer.data}, status=status.HTTP_200_OK)

    # ADD FACILITY
    def post(self, request, property_id):
        property_obj = get_object_or_404(Property,id=property_id,property_admin=request.user)
        serializer = FacilitySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(property=property_obj)
            return Response({'status': 'success','message': 'Facility added successfully','data': serializer.data}, status=status.HTTP_201_CREATED)
        return Response({'status': 'error','errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


# ==========================================
# DELETE FACILITY
# DELETE - Remove facility from property
# ==========================================

class FacilityDeleteAPIView(APIView):
    permission_classes = [IsPropertyAdmin]

    def delete(self, request, facility_id):
        facility = get_object_or_404(Facility,id=facility_id, property__property_admin=request.user)
        facility.delete()
        return Response({'status': 'success','message': 'Facility deleted successfully'}, status=status.HTTP_200_OK)