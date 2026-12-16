
from rest_framework import serializers
from rooms.models import Room


class RoomSerializer(serializers.ModelSerializer):

    class Meta:
        model = Room

        fields = [
            'id',
            'property',
            'room_number',
            'room_type',
            'floor_number',
            'rent_amount',
            'capacity',
            'available_beds',
            'status',
            'description',
            'created_at'
        ]

        read_only_fields = ['id', 'created_at']

    def validate_property(self, value):

        request = self.context.get('request')

        if request and request.user.role == 'property_admin':
            if value.property_admin != request.user:
                raise serializers.ValidationError(
                    "You can add rooms only to your own properties."
                )

        return value

    def validate(self, data):

        capacity = data.get(
            'capacity',
            self.instance.capacity if self.instance else None
        )

        available_beds = data.get(
            'available_beds',
            self.instance.available_beds if self.instance else None
        )

        if capacity is not None and available_beds is not None:
            if available_beds > capacity:
                raise serializers.ValidationError({
                    'available_beds':
                    'Available beds cannot exceed room capacity.'
                })

        return data
