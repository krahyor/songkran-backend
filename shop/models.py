from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Greatest, Least
from pgvector.django import VectorField

from .search import search_vector


class Item(models.Model):
    class Kind(models.TextChoices):
        FOOD = "food", "อาหาร"
        GOODS = "goods", "ของใช้"

    kind = models.CharField(max_length=5, choices=Kind)
    name = models.CharField(max_length=180)
    category = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    available = models.BooleanField(default=True)
    embedding = VectorField(dimensions=256, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(price__gte=0), name="item_nonnegative_price")]

    def save(self, *args, **kwargs):
        self.embedding = search_vector(f"{self.name} {self.category} {self.description}")
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"embedding"}
        super().save(*args, **kwargs)


class Banner(models.Model):
    title = models.CharField(max_length=180)
    image_url = models.URLField()
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.SET_NULL)
    active = models.BooleanField(default=True)


class Coupon(models.Model):
    code = models.SlugField(unique=True)
    discount = models.DecimalField(max_digits=10, decimal_places=2)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(discount__gt=0), name="positive_coupon_discount")]


class Friendship(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="+", on_delete=models.CASCADE)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="+", on_delete=models.CASCADE)
    accepted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(sender=F("recipient")), name="different_friends"),
            models.UniqueConstraint(
                Least("sender_id", "recipient_id"), Greatest("sender_id", "recipient_id"), name="unique_pair"
            ),
        ]


class Message(models.Model):
    friendship = models.ForeignKey(Friendship, on_delete=models.CASCADE)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)


class CartLine(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "item"], name="one_cart_line_per_item")]


class Order(models.Model):
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="+", on_delete=models.PROTECT)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="+", on_delete=models.PROTECT)
    delivery_address = models.TextField()
    gift_note = models.CharField(max_length=300, blank=True)
    lines = models.JSONField()
    coupon_code = models.CharField(max_length=50, blank=True)
    discount = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=16,
        default="placed",
        choices=[
            ("placed", "Placed"),
            ("preparing", "Preparing"),
            ("in_transit", "In transit"),
            ("delivered", "Delivered"),
        ],
    )
