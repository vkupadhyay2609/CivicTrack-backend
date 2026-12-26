
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


# ------------------------------------------
# CITIZEN REGISTRATION SERIALIZER
# ------------------------------------------

class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    email = serializers.EmailField(
        required=True,
        allow_blank=False
    )

    phone = serializers.CharField(
        required=False,
        allow_blank=True
    )

    class Meta:
        model = User

        fields = [
            'username',
            'email',
            'password',
            'phone'
        ]

    def validate_email(self, value):

        if User.objects.filter(
            email__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate_username(self, value):

        if User.objects.filter(
            username__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def create(self, validated_data):

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone=validated_data.get('phone', ''),
            role='CITIZEN'
        )

        return user


# ------------------------------------------
# WORKER MANAGEMENT SERIALIZER
# ------------------------------------------

class WorkerSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        required=False,
        validators=[validate_password]
    )

    email = serializers.EmailField(
        required=True,
        allow_blank=False
    )

    phone = serializers.CharField(
        required=False,
        allow_blank=True
    )

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'email',
            'password',
            'phone',
            'role',
            'is_active'
        ]

        read_only_fields = [
            'id',
            'role'
        ]

    # Check duplicate email
    def validate_email(self, value):

        existing_users = User.objects.filter(
            email__iexact=value
        )

        if self.instance:
            existing_users = existing_users.exclude(
                id=self.instance.id
            )

        if existing_users.exists():

            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    # Check duplicate username
    def validate_username(self, value):

        existing_users = User.objects.filter(
            username__iexact=value
        )

        if self.instance:
            existing_users = existing_users.exclude(
                id=self.instance.id
            )

        if existing_users.exists():

            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    # Create worker
    def create(self, validated_data):

        password = validated_data.pop(
            'password',
            None
        )

        if not password:

            raise serializers.ValidationError({
                "password": "Password is required when creating a worker."
            })

        worker = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=password,
            phone=validated_data.get('phone', ''),
            role='WORKER'
        )

        return worker

    # Update worker
    def update(self, instance, validated_data):

        password = validated_data.pop(
            'password',
            None
        )

        for attribute, value in validated_data.items():

            setattr(
                instance,
                attribute,
                value
            )

        if password:
            instance.set_password(password)

        instance.save()

        return instance
