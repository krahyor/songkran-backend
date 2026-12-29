from django.urls import reverse
from rest_framework.permissions import IsAuthenticated
from rest_framework.settings import api_settings
from rest_framework.test import APIClient


def test_health_is_public_and_does_not_need_database_access():
    path = reverse("core:health")
    assert path == "/api/v1/health/"
    response = APIClient().get(path)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_rejects_writes():
    assert APIClient().post(reverse("core:health")).status_code == 405


def test_new_views_require_authentication_by_default():
    assert api_settings.DEFAULT_PERMISSION_CLASSES == [IsAuthenticated]


def test_schema_and_documentation():
    client = APIClient()
    response = client.get(reverse("schema"), {"format": "json"})
    assert response.status_code == 200
    schema = response.json()
    health = schema["paths"][reverse("core:health")]["get"]
    assert "200" in health["responses"]
    assert client.get(reverse("docs")).status_code == 200
