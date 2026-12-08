from django.contrib.auth import authenticate
from rest_framework import serializers, status
from rest_framework.exceptions import APIException

from apps.accounts.models import User


class InvalidCredentials(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Credenciales inválidas."
    default_code = "invalid_credentials"


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get("request"),
            username=attrs["username"],
            password=attrs["password"],
        )
        if user is None:
            raise InvalidCredentials()
        attrs["user"] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="get_full_name", read_only=True)
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "roles",
            "is_staff",
            "is_superuser",
        )
        read_only_fields = fields

    def get_roles(self, obj: User) -> list[str]:
        return obj.role_names


class LoginResponseSerializer(serializers.Serializer):
    user = UserSerializer()
    csrfToken = serializers.CharField()
