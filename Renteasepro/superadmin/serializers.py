from rest_framework import serializers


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


def superadmin_profile_data(user):
    return {
        'user_id': user.id,
        'full_name': display_full_name(user),
        'email': user.email,
        'phone': user.phone,
        'role': user.role,
        'last_login': user.last_login,
    }


class SuperAdminLoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class SuperAdminProfileUpdateSerializer(serializers.Serializer):

    full_name = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=301,
    )
    phone = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=15,
    )
    old_password = serializers.CharField(
        required=False,
        write_only=True,
        trim_whitespace=False,
    )
    new_password = serializers.CharField(
        required=False,
        write_only=True,
        min_length=8,
        trim_whitespace=False,
    )

    def validate_full_name(self, value):
        split_full_name(value)
        return value.strip()

    def validate(self, attrs):
        old_password = attrs.get('old_password')
        new_password = attrs.get('new_password')
        if old_password is None and new_password is None:
            return attrs

        errors = {}
        if not old_password:
            errors['old_password'] = [
                'Old password is required when changing the password.'
            ]
        if not new_password:
            errors['new_password'] = [
                'New password is required when changing the password.'
            ]
        if errors:
            raise serializers.ValidationError(errors)

        user = self.context['request'].user
        if not user.check_password(old_password):
            raise serializers.ValidationError({
                'old_password': ['Old password is incorrect.']
            })
        return attrs
