"""API token endpoints: obtain (with rotation of expired tokens) and revoke."""
from django.db import transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import token_expires_at, token_is_expired

TOKEN_RESPONSE = inline_serializer(
    name="TokenResponse",
    fields={"token": serializers.CharField(), "expires_at": serializers.DateTimeField(allow_null=True)},
)


class ObtainExpiringTokenView(ObtainAuthToken):
    """POST username/password -> a token; an expired token is replaced by a fresh one."""

    @extend_schema(responses={200: TOKEN_RESPONSE})
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        with transaction.atomic():
            token, created = Token.objects.select_for_update().get_or_create(user=user)
            if not created and token_is_expired(token):
                token.delete()
                token = Token.objects.create(user=user)
        return Response({"token": token.key, "expires_at": token_expires_at(token)})


class RevokeTokenView(APIView):
    """POST -> 204. Deletes the caller's API token (signs out every API client)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: OpenApiResponse(description="Token revoked.")})
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
