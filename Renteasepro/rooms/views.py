from django.shortcuts import render

# Create your views here.

from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from rooms.models import Room
from rooms.serializers import RoomSerializer
from rooms.permissions import CanViewRoom


# LIST AND CREATE ROOMS

class RoomListCreateAPIView(APIView):

    permission_classes = [CanViewRoom]

    # VIEW ALL ROOMS

    def get(self, request):

        if request.user.role == 'superadmin':

            rooms = Room.objects.all()

        elif request.user.role == 'property_admin':

            rooms = Room.objects.filter(
                property__property_admin=request.user
            )

        else:

            rooms = Room.objects.filter(
                status='available'
            )

        # FILTER BY PROPERTY

        property_id = request.query_params.get('property')

        if property_id:
            rooms = rooms.filter(property_id=property_id)

        # FILTER BY ROOM STATUS

        room_status = request.query_params.get('status')

        if room_status:
            rooms = rooms.filter(status=room_status)

        serializer = RoomSerializer(
            rooms,
            many=True
        )

        return Response({
            'message': 'Room list retrieved successfully',
            'count': rooms.count(),
            'data': serializer.data
        }, status=status.HTTP_200_OK)


    # CREATE ROOM

    def post(self, request):

        if request.user.role != 'property_admin':

            return Response({
                'message': 'Only Property Admin can create rooms'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = RoomSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Room created successfully',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# VIEW, UPDATE AND DELETE ROOM

class RoomDetailAPIView(APIView):

    permission_classes = [CanViewRoom]


    # GET ROOM OBJECT

    def get_object(self, request, room_id):

        if request.user.role == 'superadmin':

            return get_object_or_404(
                Room,
                id=room_id
            )

        elif request.user.role == 'property_admin':

            return get_object_or_404(
                Room,
                id=room_id,
                property__property_admin=request.user
            )

        else:

            return get_object_or_404(
                Room,
                id=room_id,
                status='available'
            )


    # VIEW SINGLE ROOM

    def get(self, request, room_id):

        room = self.get_object(request, room_id)

        serializer = RoomSerializer(room)

        return Response({
            'message': 'Room details retrieved successfully',
            'data': serializer.data
        }, status=status.HTTP_200_OK)


    # UPDATE ROOM

    def put(self, request, room_id):

        if request.user.role != 'property_admin':

            return Response({
                'message': 'Only Property Admin can update rooms'
            }, status=status.HTTP_403_FORBIDDEN)

        room = self.get_object(request, room_id)

        serializer = RoomSerializer(
            room,
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Room updated successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


    # PARTIAL UPDATE ROOM

    def patch(self, request, room_id):

        if request.user.role != 'property_admin':

            return Response({
                'message': 'Only Property Admin can update rooms'
            }, status=status.HTTP_403_FORBIDDEN)

        room = self.get_object(request, room_id)

        serializer = RoomSerializer(
            room,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Room updated successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


    # DELETE ROOM

    def delete(self, request, room_id):

        if request.user.role != 'property_admin':

            return Response({
                'message': 'Only Property Admin can delete rooms'
            }, status=status.HTTP_403_FORBIDDEN)

        room = self.get_object(request, room_id)

        room.delete()

        return Response({
            'message': 'Room deleted successfully'
        }, status=status.HTTP_200_OK)
