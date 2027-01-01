"""URL configuration for SwasthyaSetu backend."""
from django.contrib import admin
from django.urls import path

from facilities.views import Facilities, Memberships
from patients import api_views as intake
from .session_views import Bootstrap, Login, Logout, Me
from .views import health

urlpatterns = [
    path("api/v1/patients/search/", intake.Search.as_view()),
    path("api/v1/patients/", intake.Register.as_view()),
    path("api/v1/patients/<str:patient_id>/", intake.Detail.as_view()),
    path("api/v1/patients/<str:patient_id>/consents/", intake.Consents.as_view()),
    path("api/v1/encounters/", intake.OpenVisit.as_view()),
    path("api/v1/encounters/<str:encounter_id>/", intake.VisitDetail.as_view()),
    path("admin/", admin.site.urls),
    # Main health endpoint documented for clients (with slash alias for browsers).
    path("api/health", health, name="health"),
    path("api/health/", health),
    path("api/v1/auth/csrf/", Bootstrap.as_view(), name="csrf-bootstrap"),
    path("api/v1/auth/login/", Login.as_view(), name="session-login"),
    path("api/v1/auth/me/", Me.as_view(), name="session-me"),
    path("api/v1/auth/logout/", Logout.as_view(), name="session-logout"),
    path("api/v1/facilities/", Facilities.as_view(), name="facility-list"),
    path("api/v1/facilities/<str:facility_id>/memberships/", Memberships.as_view(), name="membership-list"),
]
