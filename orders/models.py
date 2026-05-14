import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def generate_order_number():
    return f'ORD-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}'


class OrderStatus(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='Статус')

    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'
        ordering = ['name']

    def __str__(self):
        return self.name


class PickupPoint(models.Model):
    address = models.CharField(max_length=300, unique=True, verbose_name='Адрес пункта выдачи')

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'
        ordering = ['address']

    def __str__(self):
        return self.address


class Order(models.Model):
    order_number = models.CharField(max_length=50, unique=True, default=generate_order_number, verbose_name='Номер заказа')
    order_date = models.DateTimeField(default=timezone.now, verbose_name='Дата заказа')
    delivery_date = models.DateTimeField(blank=True, null=True, verbose_name='Дата доставки')
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders', verbose_name='Клиент')
    status = models.ForeignKey(OrderStatus, on_delete=models.CASCADE, verbose_name='Статус')
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.CASCADE, verbose_name='Пункт выдачи')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-order_date']

    def __str__(self):
        return self.order_number

    @property
    def total_price(self):
        return sum((item.total_price for item in self.items.all()), Decimal('0.00'))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name='Количество')
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))], verbose_name='Цена')

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'
        unique_together = ('order', 'product')
        ordering = ['product__name']

    def __str__(self):
        return f'{self.product} x {self.quantity}'

    @property
    def total_price(self):
        return self.price * self.quantity
