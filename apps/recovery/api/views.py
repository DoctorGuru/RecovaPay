from drf_spectacular.utils import extend_schema

from rest_framework import filters
from rest_framework import generics
from rest_framework.permissions import (
    IsAuthenticated,
)

from apps.recovery.models import Recovery

from .serializers import (
    RecoveryDetailSerializer,
    RecoveryListSerializer,
)


@extend_schema(
    tags=["Recovery"],
    summary="List recovery cases",
)
class RecoveryListView(
    generics.ListAPIView
):

    serializer_class = RecoveryListSerializer

    permission_classes = [
        IsAuthenticated
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "order_id",
        "email",
        "phone",
    ]

    ordering_fields = [
        "created_at",
        "amount",
        "status",
    ]

    ordering = [
        "-created_at",
    ]

    def get_queryset(self):

        user = self.request.user

        merchant = getattr(
            user,
            "merchant",
            None,
        )

        if not merchant:
            return Recovery.objects.none()

        return (
            Recovery.objects
            .filter(
                merchant=merchant
            )
            .select_related("merchant")
        )


@extend_schema(
    tags=["Recovery"],
    summary="Recovery case detail",
)
class RecoveryDetailView(
    generics.RetrieveAPIView
):

    serializer_class = (
        RecoveryDetailSerializer
    )

    permission_classes = [
        IsAuthenticated
    ]

    lookup_field = "id"

    def get_queryset(self):

        user = self.request.user

        merchant = getattr(
            user,
            "merchant",
            None,
        )

        if not merchant:
            return Recovery.objects.none()

        return (
            Recovery.objects
            .filter(
                merchant=merchant
            )
            .prefetch_related(
                "attempts"
            )
        )