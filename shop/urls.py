from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("items", views.ItemViewSet)
router.register("friends", views.FriendViewSet, basename="friend")
router.register("messages", views.MessageViewSet, basename="message")
router.register("orders", views.OrderViewSet, basename="order")

urlpatterns = [
    path("banners/", views.BannerList.as_view()),
    path("coupons/", views.CouponList.as_view()),
    path("cart/", views.CartList.as_view()),
    path("cart/items/<int:item_id>/", views.CartItem.as_view()),
    path("me/badges/", views.Badges.as_view()),
    *router.urls,
]
