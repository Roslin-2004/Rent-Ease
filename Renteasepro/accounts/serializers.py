
from rest_framework import serializers
from accounts.models import CustomUser



class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'password',
            'phone',
            'role'
        ]
        read_only_fields = ['id', ]

    def validate_role(self, value):
        allowed_roles = ['resident', 'nonresident']

        if value not in allowed_roles:
            raise serializers.ValidationError(
                "You are not allowed to register with this role."
            )

        return value

    def create(self, validated_data):

        user = CustomUser.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone=validated_data['phone'],
            role=validated_data['role']
        )

        return user



class LoginSerializer(serializers.Serializer):

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class ProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = CustomUser
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'role'
        ]

        read_only_fields = ['id', 'username', 'email', 'role']


class ChangePasswordSerializer(serializers.Serializer):

    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(
        write_only=True,
        min_length=8
    )
