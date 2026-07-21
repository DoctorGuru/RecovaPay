
from rest_framework.permissions import IsAuthenticated


class IsMerchantUser(IsAuthenticated):
    """
    Placeholder merchant permission.
    """
    pass