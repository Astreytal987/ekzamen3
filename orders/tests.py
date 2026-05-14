from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from products.models import Category, Manufacturer, Product, Supplier, Unit

from .models import Order, OrderItem, OrderStatus, PickupPoint


class OrderAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client_group, created = Group.objects.get_or_create(name='Клиенты')
        cls.manager_group, created = Group.objects.get_or_create(name='Менеджеры')
        cls.client_user = User.objects.create_user(username='client', password='pass')
        cls.other_client = User.objects.create_user(username='other', password='pass')
        cls.manager = User.objects.create_user(username='manager', password='pass')
        cls.client_user.groups.add(cls.client_group)
        cls.other_client.groups.add(cls.client_group)
        cls.manager.groups.add(cls.manager_group)

        category = Category.objects.create(name='Резисторы')
        manufacturer = Manufacturer.objects.create(name='ЭлектроКом')
        supplier = Supplier.objects.create(name='Склад')
        unit = Unit.objects.create(name='Штука', abbreviation='шт')
        cls.product = Product.objects.create(
            name='Резистор 10 кОм',
            category=category,
            description='',
            manufacturer=manufacturer,
            supplier=supplier,
            price=Decimal('10.00'),
            unit=unit,
            quantity=100,
        )
        cls.status, created = OrderStatus.objects.get_or_create(name='Новый')
        cls.pickup_point, created = PickupPoint.objects.get_or_create(address='Главный пункт выдачи')
        cls.order = Order.objects.create(
            customer=cls.client_user,
            status=cls.status,
            pickup_point=cls.pickup_point,
        )
        OrderItem.objects.create(order=cls.order, product=cls.product, quantity=2, price=cls.product.final_price)

    def test_guest_is_redirected_from_orders(self):
        response = self.client.get(reverse('orders:order_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_client_sees_own_orders(self):
        self.client.login(username='client', password='pass')
        response = self.client.get(reverse('orders:order_list'))
        self.assertContains(response, self.order.order_number)

    def test_client_cannot_update_other_order(self):
        other_order = Order.objects.create(
            customer=self.other_client,
            status=self.status,
            pickup_point=self.pickup_point,
        )
        self.client.login(username='client', password='pass')
        response = self.client.get(reverse('orders:order_update', args=[other_order.pk]))
        self.assertRedirects(response, reverse('orders:order_list'))

    def test_manager_sees_all_orders(self):
        other_order = Order.objects.create(
            customer=self.other_client,
            status=self.status,
            pickup_point=self.pickup_point,
        )
        self.client.login(username='manager', password='pass')
        response = self.client.get(reverse('orders:order_list'))
        self.assertContains(response, self.order.order_number)
        self.assertContains(response, other_order.order_number)

    def test_client_creates_order(self):
        self.client.login(username='client', password='pass')
        response = self.client.post(reverse('orders:order_create'), {
            'pickup_point': self.pickup_point.pk,
            'delivery_date': '',
            'items-TOTAL_FORMS': '3',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.pk,
            'items-0-quantity': '3',
            'items-1-product': '',
            'items-1-quantity': '',
            'items-2-product': '',
            'items-2-quantity': '',
        })
        self.assertRedirects(response, reverse('orders:order_list'))
        created_order = Order.objects.exclude(pk=self.order.pk).get()
        self.assertEqual(created_order.customer, self.client_user)
        self.assertEqual(created_order.items.get().quantity, 3)
