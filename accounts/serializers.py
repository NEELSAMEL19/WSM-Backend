
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


def _validate_password_strength(value, user=None):
    try:
        validate_password(value, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages) from exc
    return value


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )
    role = serializers.ChoiceField(
        choices=[
            ('AUDITOR', 'Auditor'),
            ('TECHNICIAN', 'Technician'),
        ],
        default='TECHNICIAN',
    )

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'role']

    def validate_password(self, value):
        user = User(
            username=self.initial_data.get('username', ''),
            email=self.initial_data.get('email', ''),
        )
        return _validate_password_strength(value, user=user)

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    role = serializers.ChoiceField(
        choices=[
            ('AUDITOR', 'Auditor'),
            ('TECHNICIAN', 'Technician'),
        ],
        required=False,
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'role', 'is_active']

    def validate(self, attrs):
        if (
            attrs.get('is_active') is False
            and self.instance.role == 'ADMIN'
            and self.instance.is_active
            and not User.objects.filter(
                role='ADMIN',
                is_active=True,
            ).exclude(pk=self.instance.pk).exists()
        ):
            raise serializers.ValidationError({
                'is_active': 'At least one active Admin account must remain.'
            })
        return attrs


class AdminPasswordResetSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        return _validate_password_strength(value, user=self.instance)

    def save(self, **kwargs):
        self.instance.set_password(self.validated_data['password'])
        self.instance.save(update_fields=['password'])
        return self.instance


class UserSerializer(serializers.ModelSerializer):

    status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'role',
            'status',
            'date_joined'
        ]
        read_only_fields = ['id', 'date_joined', 'status']

    def get_status(self, obj):
        return 'Active' if obj.is_active else 'Inactive'
