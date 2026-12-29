from django.db import IntegrityError, connection, transaction
from django.db.models import Case, Q, Sum, When
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from drf_spectacular.utils import OpenApiParameter, extend_schema
from pgvector.django import CosineDistance
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.query import read_search_query

from . import services
from .models import Banner, CartLine, Friendship, Item, Message, Order
from .search import search_vector
from .serializers import (
    BadgeSerializer,
    BannerSerializer,
    CartLineSerializer,
    CheckoutSerializer,
    CouponSerializer,
    FriendshipSerializer,
    ItemSerializer,
    MessageSerializer,
    OrderSerializer,
    QuantitySerializer,
)


class ItemViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ItemSerializer
    permission_classes = [AllowAny]
    queryset = Item.objects.filter(available=True).order_by("id")

    @extend_schema(
        parameters=[OpenApiParameter("q", str), OpenApiParameter("kind", str, enum=["food", "goods"])]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        items = super().get_queryset()
        if self.action != "list":
            return items
        if kind := self.request.query_params.get("kind"):
            items = items.filter(kind=kind)
        query = read_search_query(self.request)
        if not query:
            return items
        if len(query) > 200:
            raise ValidationError({"q": "Use at most 200 characters."})
        match = Q(name__icontains=query) | Q(category__icontains=query) | Q(description__icontains=query)
        if connection.vendor != "postgresql":
            return items.filter(match)
        return (
            items.alias(
                distance=CosineDistance("embedding", search_vector(query)),
                exact=Case(When(match, then=0), default=1),
            )
            .filter(match | Q(distance__lt=0.65))
            .order_by("exact", "distance", "id")
        )


@method_decorator(cache_page(60, key_prefix="banners"), name="list")
class BannerList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = BannerSerializer
    queryset = Banner.objects.filter(active=True).order_by("id")


class CouponList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CouponSerializer

    def get_queryset(self):
        return services.active_coupons().order_by("expires_at", "id")


class FriendViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "delete", "options", "head"]
    serializer_class = FriendshipSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Friendship.objects.none()
        return services.friendships(self.request.user).order_by("id")

    def perform_create(self, serializer):
        if serializer.validated_data["recipient"] == self.request.user:
            raise ValidationError({"recipient": "Choose another user."})
        try:
            with transaction.atomic():
                serializer.save(sender=self.request.user)
        except IntegrityError as exc:
            raise ValidationError("This friendship already exists.") from exc

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        friendship = self.get_object()
        if friendship.recipient_id != request.user.pk:
            raise ValidationError("Only the recipient can accept this request.")
        friendship.accepted = True
        friendship.save(update_fields=["accepted"])
        return Response(self.get_serializer(friendship).data)


class MessageViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "options", "head"]
    serializer_class = MessageSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Message.objects.none()
        return Message.objects.filter(friendship__in=services.friendships(self.request.user)).order_by("-id")

    def perform_create(self, serializer):
        friendship = serializer.validated_data["friendship"]
        if not services.friendships(self.request.user).filter(pk=friendship.pk, accepted=True).exists():
            raise ValidationError("Choose an accepted friendship.")
        serializer.save(sender=self.request.user)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        message = self.get_object()
        if message.sender_id == request.user.pk:
            raise ValidationError("Only the recipient can mark the message as read.")
        message.read = True
        message.save(update_fields=["read"])
        return Response(self.get_serializer(message).data)


class CartList(generics.ListAPIView):
    serializer_class = CartLineSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return CartLine.objects.none()
        return CartLine.objects.filter(owner=self.request.user).select_related("item").order_by("id")


class CartItem(APIView):
    @extend_schema(request=QuantitySerializer, responses={204: None})
    def put(self, request, item_id):
        serializer = QuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.set_quantity(request.user, item_id, serializer.validated_data["quantity"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        user = self.request.user
        return Order.objects.filter(Q(buyer=user) | Q(recipient=user)).order_by("-id")

    @extend_schema(request=CheckoutSerializer, responses={201: OrderSerializer})
    @action(detail=False, methods=["post"])
    def checkout(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.checkout(request.user, serializer.validated_data)
        return Response(self.get_serializer(order).data, status=status.HTTP_201_CREATED)


class Badges(APIView):
    @extend_schema(responses=BadgeSerializer)
    def get(self, request):
        user = request.user
        return Response(
            {
                "cart_quantity": CartLine.objects.filter(owner=user).aggregate(n=Sum("quantity", default=0))[
                    "n"
                ],
                "unread_messages": Message.objects.filter(
                    friendship__in=services.friendships(user), read=False
                )
                .exclude(sender=user)
                .count(),
            }
        )
