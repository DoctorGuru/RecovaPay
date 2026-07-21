from drf_spectacular.utils import (
    extend_schema,
)

from rest_framework.response import (
    Response,
)
from rest_framework.views import (
    APIView,
)


@extend_schema(
    tags=["System"],
    summary="Health check",
    responses={
        200: {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string"
                }
            }
        }
    },
)
class HealthView(APIView):

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "status": "ok"
            }
        )