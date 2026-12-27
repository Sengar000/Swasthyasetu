"""URL configuration for SwasthyaSetu backend."""
from django.contrib import admin
from django.urls import path

from .views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    # Main health endpoint documented for clients (with slash alias for browsers).
    path("api/health", health, name="health"),
    path("api/health/", health),
]
