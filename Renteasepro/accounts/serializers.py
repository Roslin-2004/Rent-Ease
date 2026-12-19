
import re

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


# SUPER ADMIN - PROPERTY & RENTAL ADMIN ACCOUNT MANAGEMENT (B.3 & B.4)

def display_full_name(user):
    return f'{user.first_name} {user.last_name}'.strip()


def split_full_name(full_name):
    """Map the API full_name onto CustomUser.first_name and last_name."""
    parts = full_name.strip().split(None, 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ''
    if len(first_name) > 150 or len(last_name) > 150:
        raise serializers.ValidationError(
            'Full name is too long.'
        )
    return first_name, last_name


PHONE_NUMBER_PATTERN = re.compile(r'^\+?[0-9]{7,15}$')


def validate_phone_number(value):
    cleaned = value.strip()
    if len(cleaned) > 15 or not PHONE_NUMBER_PATTERN.match(cleaned):
        raise serializers.ValidationError('Enter a valid phone number.')
    return cleaned


def generate_unique_username(email):
    """Build a unique username derived from the admin's email address."""
    local_part = email.split('@', 1)[0].lower()
    base = re.sub(r'[^a-z0-9._+-]', '', local_part) or 'property_admin'
    base = base[:140]
    candidate = base
    suffix = 1
    while CustomUser.objects.filter(username=candidate).exists():
        suffix_str = f'_{suffix}'
        candidate = f'{base[:150 - len(suffix_str)]}{suffix_str}'
        suffix += 1
    return candidate


def admin_account_summary_data(user, assigned_properties_count=None):
    if assigned_properties_count is None:
        assigned_properties_count = getattr(user, 'assigned_properties_count', None)
    if assigned_properties_count is None:
        assigned_properties_count = user.properties.count()
    return {
        'admin_id': user.id,
        'full_name': display_full_name(user),
        'email': user.email,
        'phone': user.phone,
        'status': 'active' if user.is_active else 'inactive',
        'assigned_properties_count': assigned_properties_count,
        'last_login': user.last_login,
    }


def admin_account_detail_data(user):
    properties = list(user.properties.order_by('id').values('id', 'name'))
    data = admin_account_summary_data(user, assigned_properties_count=len(properties))
    data['assigned_properties'] = [
        {'property_id': prop['id'], 'name': prop['name']}
        for prop in properties
    ]
    data['created_at'] = user.date_joined
    return data


class AdminCreateSerializer(serializers.Serializer):

    full_name = serializers.CharField(allow_blank=False, max_length=301)
    email = serializers.EmailField()
    phone = serializers.CharField(allow_blank=False, max_length=15)
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        trim_whitespace=False,
        error_messages={
            'min_length': 'Password must be at least 8 characters long.',
        },
    )
    property_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        default=list,
        allow_empty=True,
    )

    def validate_full_name(self, value):
        split_full_name(value)
        return value.strip()

    def validate_email(self, value):
        email = value.strip()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                'A user with this email already exists.'
            )
        return email

    def validate_phone(self, value):
        return validate_phone_number(value)

    def validate_property_ids(self, value):
        return list(dict.fromkeys(value))


class AdminUpdateSerializer(serializers.Serializer):

    full_name = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=301,
    )
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=15,
    )

    def validate_full_name(self, value):
        split_full_name(value)
        return value.strip()

    def validate_email(self, value):
        email = value.strip()
        admin = self.context.get('admin')
        qs = CustomUser.objects.filter(email__iexact=email)
        if admin is not None:
            qs = qs.exclude(id=admin.id)
        if qs.exists():
            raise serializers.ValidationError(
                'A user with this email already exists.'
            )
        return email

    def validate_phone(self, value):
        return validate_phone_number(value)


class AdminAssignPropertiesSerializer(serializers.Serializer):

    property_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=True,
        allow_empty=True,
    )

    def validate_property_ids(self, value):
        return list(dict.fromkeys(value))


class AdminResetPasswordSerializer(serializers.Serializer):

    send_email = serializers.BooleanField(required=False, default=True)


class AdminDeactivateSerializer(serializers.Serializer):

    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )
    reassign_to_admin_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
    )
