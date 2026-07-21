from rest_framework.permissions import BasePermission


class IsMerchantUser(BasePermission):
    """
    Allows access only to authenticated users
    associated with a merchant.
    """

    message = "You must belong to a merchant account."

    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and user.merchant is not None
        )