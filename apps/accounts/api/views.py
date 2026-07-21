from drf_spectacular.utils import extend_schema

from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    CurrentUserSerializer,
)


@extend_schema(
    tags=["Accounts"],
    summary="Current authenticated user",
    responses=CurrentUserSerializer,
)
class MeView(APIView):

    permission_classes = [
        IsAuthenticated
    ]

    def get(self, request):

        serializer = CurrentUserSerializer(request.user)
        return Response(serializer.data)