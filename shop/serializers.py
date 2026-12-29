from rest_framework import serializers

from .models import Banner, CartLine, Coupon, Friendship, Item, Message, Order


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["id", "kind", "name", "category", "description", "price"]


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banner
        fields = ["id", "title", "image_url", "item"]


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = ["id", "code", "discount", "expires_at"]


class FriendshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Friendship
        fields = ["id", "sender", "recipient", "accepted"]
        read_only_fields = ["sender", "accepted"]


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "friendship", "sender", "text", "created_at", "read"]
        read_only_fields = ["sender", "read"]


class CartLineSerializer(serializers.ModelSerializer):
    item = ItemSerializer(read_only=True)

    class Meta:
        model = CartLine
        fields = ["item", "quantity"]


class QuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=0, max_value=99)


class CheckoutSerializer(serializers.Serializer):
    recipient = serializers.IntegerField(min_value=1, required=False)
    delivery_address = serializers.CharField(max_length=600)
    gift_note = serializers.CharField(max_length=300, required=False, allow_blank=True)
    coupon_code = serializers.SlugField(max_length=50, required=False)


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            "id",
            "buyer",
            "recipient",
            "delivery_address",
            "gift_note",
            "lines",
            "coupon_code",
            "discount",
            "total",
            "created_at",
            "status",
        ]


class BadgeSerializer(serializers.Serializer):
    cart_quantity = serializers.IntegerField()
    unread_messages = serializers.IntegerField()
