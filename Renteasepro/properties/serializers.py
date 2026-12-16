from rest_framework import serializers
from properties.models import Property


class PropertySerializer(serializers.ModelSerializer):

    class Meta:
        model = Property

        fields = [
            'id',
            'name',
            'property_type',
            'address_line',
            'city',
            'state',
            'pincode',
            'total_rooms',
            'description',
            'status',
            'created_at'
        ]

        read_only_fields = ['id', 'created_at']

    def validate_pincode(self, value):

        if len(value) != 6 or not value.isdigit():
            raise serializers.ValidationError(
                "Enter a valid 6-digit pincode."
            )

        return value