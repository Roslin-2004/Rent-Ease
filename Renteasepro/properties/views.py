from django.shortcuts import render

# Create your views here.
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from properties.permissions import IsPropertyAdmin, CanViewProperty
from properties.models import Property
from properties.serializers import PropertySerializer
from properties.permissions import IsPropertyAdmin


# LIST AND CREATE PROPERTY

class PropertyListCreateAPIView(APIView):

    permission_classes = [CanViewProperty]

    def get(self, request):

        if request.user.role == 'superadmin':
            properties = Property.objects.all()

        else:
            properties = Property.objects.filter(
                property_admin=request.user
            )

        serializer = PropertySerializer(properties, many=True)

        return Response(serializer.data)

    def post(self, request):

        if request.user.role != 'property_admin':
            return Response({
                'message': 'Only Property Admin can create properties'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = PropertySerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(property_admin=request.user)

            return Response({
                'message': 'Property created successfully',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# VIEW, UPDATE AND DELETE PROPERTY

class PropertyDetailAPIView(APIView):

    permission_classes = [IsAuthenticated, IsPropertyAdmin]

    def get_object(self, request, property_id):

        return get_object_or_404(
            Property,
            id=property_id,
            property_admin=request.user
        )

    # VIEW PROPERTY

    def get(self, request, property_id):

        property_obj = self.get_object(request, property_id)

        serializer = PropertySerializer(property_obj)

        return Response({
            'status': 'success',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    # UPDATE PROPERTY

    def put(self, request, property_id):

        property_obj = self.get_object(request, property_id)

        serializer = PropertySerializer(
            property_obj,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'status': 'success',
                'message': 'Property updated successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            'status': 'error',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # DELETE PROPERTY

    def delete(self, request, property_id):

        property_obj = self.get_object(request, property_id)

        property_obj.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)