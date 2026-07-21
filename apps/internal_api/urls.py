from django.urls import include, path

urlpatterns = [
    path("shopify/", include("apps.shopify_integration.urls"),),
    
]