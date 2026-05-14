from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.roles import get_user_role, role_required

from .forms import OrderForm, OrderItemFormSet
from .models import Order, OrderStatus, PickupPoint


def get_default_status():
    status, created = OrderStatus.objects.get_or_create(name='Новый')
    return status


def get_default_pickup_point():
    pickup_point = PickupPoint.objects.order_by('address').first()
    if pickup_point:
        return pickup_point
    pickup_point, created = PickupPoint.objects.get_or_create(address='Главный пункт выдачи')
    return pickup_point


def order_queryset():
    return Order.objects.select_related('customer', 'status', 'pickup_point').prefetch_related('items__product')


def get_order_for_request(request, pk):
    order = get_object_or_404(order_queryset(), pk=pk)
    if get_user_role(request.user) == 'client' and order.customer_id != request.user.id:
        messages.error(request, 'У вас нет доступа к этому заказу.')
        return None
    return order


def save_order_items(formset):
    items = formset.save(commit=False)

    for item in formset.deleted_objects:
        item.delete()

    for item in items:
        item.price = item.product.final_price
        item.save()


@login_required
@role_required('client', 'manager', 'admin')
def order_list(request):
    user_role = get_user_role(request.user)
    orders = order_queryset()

    if user_role == 'client':
        orders = orders.filter(customer=request.user)

    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')

    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(customer__username__icontains=search_query) |
            Q(customer__first_name__icontains=search_query) |
            Q(customer__last_name__icontains=search_query) |
            Q(items__product__name__icontains=search_query)
        ).distinct()

    if status_filter:
        orders = orders.filter(status_id=status_filter)

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'orders/order_list.html', {
        'page_obj': page_obj,
        'statuses': OrderStatus.objects.all(),
        'search_query': search_query,
        'status_filter': status_filter,
        'user_role': user_role,
        'can_manage_all_orders': user_role in ('manager', 'admin'),
    })


@login_required
@role_required('client', 'manager', 'admin')
def order_create(request):
    user_role = get_user_role(request.user)

    if request.method == 'POST':
        form = OrderForm(request.POST, user_role=user_role)
        order = Order(status=get_default_status(), pickup_point=get_default_pickup_point())
        formset = OrderItemFormSet(request.POST, instance=order)

        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            if user_role == 'client':
                order.customer = request.user
                order.status = get_default_status()
            order.save()
            formset.instance = order
            save_order_items(formset)
            messages.success(request, 'Заказ успешно создан.')
            return redirect('orders:order_list')
    else:
        form = OrderForm(user_role=user_role, initial={
            'status': get_default_status(),
            'pickup_point': get_default_pickup_point(),
        })
        formset = OrderItemFormSet(instance=Order())

    return render(request, 'orders/order_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Создать заказ',
        'user_role': user_role,
    })


@login_required
@role_required('client', 'manager', 'admin')
def order_update(request, pk):
    user_role = get_user_role(request.user)
    order = get_order_for_request(request, pk)
    if order is None:
        return redirect('orders:order_list')

    if request.method == 'POST':
        form = OrderForm(request.POST, instance=order, user_role=user_role)
        formset = OrderItemFormSet(request.POST, instance=order)
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            if user_role == 'client':
                order.customer = request.user
            order.save()
            save_order_items(formset)
            messages.success(request, 'Заказ успешно обновлен.')
            return redirect('orders:order_list')
    else:
        form = OrderForm(instance=order, user_role=user_role)
        formset = OrderItemFormSet(instance=order)

    return render(request, 'orders/order_form.html', {
        'form': form,
        'formset': formset,
        'order': order,
        'title': 'Редактировать заказ',
        'user_role': user_role,
    })


@login_required
@role_required('client', 'manager', 'admin')
def order_delete(request, pk):
    order = get_order_for_request(request, pk)
    if order is None:
        return redirect('orders:order_list')

    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Заказ успешно удален.')
        return redirect('orders:order_list')

    return render(request, 'orders/order_confirm_delete.html', {
        'order': order,
        'user_role': get_user_role(request.user),
    })
