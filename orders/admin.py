from django.contrib import admin

from .models import Order, OrderItem, OrderStatus, PickupPoint


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer', 'status', 'pickup_point', 'order_date', 'delivery_date')
    list_filter = ('status', 'pickup_point')
    search_fields = ('order_number', 'customer__username', 'customer__first_name', 'customer__last_name')
    inlines = [OrderItemInline]


@admin.register(OrderStatus)
class OrderStatusAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(PickupPoint)
class PickupPointAdmin(admin.ModelAdmin):
    list_display = ('address',)
