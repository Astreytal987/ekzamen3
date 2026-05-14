from django import forms
from django.contrib.auth import get_user_model
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import Order, OrderItem
from products.models import Product


class OrderForm(forms.ModelForm):
    delivery_date = forms.DateTimeField(
        required=False,
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}, format='%Y-%m-%dT%H:%M'),
        label='Дата доставки',
    )

    class Meta:
        model = Order
        fields = ['customer', 'status', 'pickup_point', 'delivery_date']
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'pickup_point': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, user_role='client', **kwargs):
        super().__init__(*args, **kwargs)
        if user_role == 'client':
            self.fields.pop('customer')
            self.fields.pop('status')
        else:
            user_model = get_user_model()
            self.fields['customer'].queryset = user_model.objects.filter(is_active=True).order_by('username')


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.order_by('name')


class BaseOrderItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        products = set()
        item_count = 0
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get('DELETE'):
                continue
            product = form.cleaned_data.get('product')
            quantity = form.cleaned_data.get('quantity')
            if product and quantity:
                item_count += 1
                if product.pk in products:
                    raise forms.ValidationError('Один товар нельзя добавить в заказ дважды.')
                products.add(product.pk)

        if item_count == 0:
            raise forms.ValidationError('Добавьте хотя бы одну позицию заказа.')


OrderItemFormSet = inlineformset_factory(
    Order,
    OrderItem,
    form=OrderItemForm,
    formset=BaseOrderItemFormSet,
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
