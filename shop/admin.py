from django.contrib import admin

from .models import Banner, Coupon, Item, Order

admin.site.register([Banner, Coupon])


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "price", "available"]
    list_filter = ["kind", "available"]
    search_fields = ["name", "category"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "buyer", "recipient", "status", "total"]
    list_filter = ["status"]
    readonly_fields = [
        "buyer",
        "recipient",
        "delivery_address",
        "gift_note",
        "lines",
        "coupon_code",
        "discount",
        "total",
        "created_at",
    ]

    def has_add_permission(self, request):
        return False
