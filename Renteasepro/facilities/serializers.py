
from rest_framework import serializers
from facilities.models import Facility


class FacilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Facility
        fields = [
            'id',
            'property',
            'name',
            'description',
            'created_at'
        ]
        read_only_fields = ['id','property','created_at']
