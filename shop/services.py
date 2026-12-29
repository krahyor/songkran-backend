from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import CartLine, Coupon, Friendship, Item, Order


def friendships(user):
    return Friendship.objects.filter(Q(sender=user) | Q(recipient=user))


def active_coupons():
    return Coupon.objects.filter(active=True, expires_at__gt=timezone.now())


def lock_cart(user):
    get_user_model().objects.select_for_update().get(pk=user.pk)


@transaction.atomic
def set_quantity(user, item_id, quantity):
    lock_cart(user)
    if not quantity:
        CartLine.objects.filter(owner=user, item_id=item_id).delete()
        return
    if not Item.objects.filter(pk=item_id, available=True).exists():
        raise ValidationError({"item": "Item is unavailable."})
    CartLine.objects.update_or_create(owner=user, item_id=item_id, defaults={"quantity": quantity})


@transaction.atomic
def checkout(user, data):
    lock_cart(user)
    recipient_id = data.get("recipient", user.pk)
    if (
        recipient_id != user.pk
        and not friendships(user)
        .filter(Q(sender_id=recipient_id) | Q(recipient_id=recipient_id), accepted=True)
        .exists()
    ):
        raise ValidationError({"recipient": "Choose yourself or an accepted friend."})
    cart = CartLine.objects.filter(owner=user)
    lines = list(cart.select_related("item").select_for_update().order_by("item_id"))
    if not lines or any(not line.item.available for line in lines):
        raise ValidationError("Your cart is empty or contains an unavailable item.")
    subtotal = sum(line.item.price * line.quantity for line in lines)
    discount = Decimal(0)
    code = data.get("coupon_code", "")
    if code:
        coupon = active_coupons().filter(code=code).first()
        if coupon is None:
            raise ValidationError({"coupon_code": "Coupon is unavailable."})
        discount = min(coupon.discount, subtotal)
    order = Order.objects.create(
        buyer=user,
        recipient_id=recipient_id,
        delivery_address=data["delivery_address"],
        gift_note=data.get("gift_note", ""),
        coupon_code=code,
        discount=discount,
        total=subtotal - discount,
        lines=[
            {
                "item": line.item_id,
                "name": line.item.name,
                "unit_price": str(line.item.price),
                "quantity": line.quantity,
            }
            for line in lines
        ],
    )
    cart.delete()
    return order
