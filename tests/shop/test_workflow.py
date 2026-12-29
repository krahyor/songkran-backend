from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from shop.models import Coupon, Item

pytestmark = pytest.mark.django_db


def test_gift_checkout_and_private_messages(django_user_model):
    buyer, friend, outsider = [django_user_model.objects.create_user(username=n) for n in ("a", "b", "c")]
    item = Item.objects.create(name="ข้าวผัด", kind="food", category="อาหาร", price="40.00")
    Coupon.objects.create(code="SAVE10", discount="10.00", expires_at=timezone.now() + timedelta(days=1))
    client = APIClient()
    assert client.get("/api/v1/items/", {"q": "ข้าว"}).data["count"] == 1
    if connection.vendor == "postgresql":
        assert client.get("/api/v1/items/", {"q": "ข้าวผัดด"}).data["count"] == 1
    assert client.get("/api/v1/cart/").status_code == 403
    client.force_authenticate(buyer)
    assert client.put(f"/api/v1/cart/items/{item.pk}/", {"quantity": 2}, format="json").status_code == 204
    assert client.get("/api/v1/me/badges/").data["cart_quantity"] == 2
    url = "/api/v1/orders/checkout/"
    gift = {"recipient": friend.pk, "delivery_address": "บ้านเพื่อน", "coupon_code": "SAVE10"}
    assert client.post(url, gift, format="json").status_code == 400
    request = client.post("/api/v1/friends/", {"recipient": friend.pk}, format="json")
    assert request.status_code == 201
    friendship = request.data["id"]
    accept = f"/api/v1/friends/{friendship}/accept/"
    assert client.post(accept).status_code == 400
    client.force_authenticate(friend)
    assert client.post(accept).status_code == 200
    msg = client.post("/api/v1/messages/", {"friendship": friendship, "text": "สวัสดี"}, format="json")
    assert msg.status_code == 201
    client.force_authenticate(buyer)
    assert client.get("/api/v1/me/badges/").data["unread_messages"] == 1
    assert client.post(f"/api/v1/messages/{msg.data['id']}/read/").status_code == 200
    assert client.get("/api/v1/me/badges/").data["unread_messages"] == 0
    order = client.post(url, gift, format="json")
    assert order.status_code == 201
    assert order.data["total"] == "70.00"
    assert client.get("/api/v1/me/badges/").data["cart_quantity"] == 0
    assert client.post(url, gift, format="json").status_code == 400
    client.force_authenticate(friend)
    assert client.get("/api/v1/orders/").data["count"] == 1
    client.force_authenticate(outsider)
    assert client.get("/api/v1/orders/").data["count"] == 0
    assert client.get("/api/v1/messages/").data["count"] == 0
    assert (
        client.post("/api/v1/messages/", {"friendship": friendship, "text": "x"}, format="json").status_code
        == 400
    )


def test_checkout_for_self_and_expired_coupon(django_user_model):
    user = django_user_model.objects.create_user(username="self")
    item = Item.objects.create(name="สบู่", kind="goods", category="ของใช้", price="35.00")
    Coupon.objects.create(code="OLD", discount="5.00", expires_at=timezone.now() - timedelta(days=1))
    client = APIClient()
    client.force_authenticate(user)
    client.put(f"/api/v1/cart/items/{item.pk}/", {"quantity": 1}, format="json")
    url = "/api/v1/orders/checkout/"
    assert (
        client.post(url, {"delivery_address": "บ้าน", "coupon_code": "OLD"}, format="json").status_code == 400
    )
    result = client.post(url, {"delivery_address": "บ้าน"}, format="json")
    assert result.status_code == 201
    assert result.data["recipient"] == user.pk
    assert result.data["total"] == "35.00"
