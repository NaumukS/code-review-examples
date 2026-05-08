from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import IntegrityError
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class UserRegistrationSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField()
    password_confirm = serializers.CharField()
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    is_staff = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")

        if User.objects.filter(username=attrs['username']).exists():
            raise serializers.ValidationError({"username": "User already exists"})

        if len(attrs['password']) < 6:
            raise serializers.ValidationError({"password": "Password too short"})

        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm', None)
        user = User.objects.create(**validated_data)
        return user


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            try:
                user = serializer.save()
            except IntegrityError as e:
                return Response({'error': str(e)}, status=400)

            send_welcome_email(user)
            token = generate_token(user)

            return Response({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_staff': user.is_staff,
                'token': token,
            })
        return Response(serializer.errors, status=400)


def send_welcome_email(user):
    send_mail(
        'Welcome',
        f'Hi {user.username}, welcome to our service!',
        'noreply@example.com',
        [user.email],
    )


def generate_token(user):
    import random
    import string
    return ''.join(random.choices(string.ascii_letters + string.digits, k=32))