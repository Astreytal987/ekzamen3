from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


ROLE_LABELS = {
    'guest': 'Гость',
    'client': 'Клиент',
    'manager': 'Менеджер',
    'admin': 'Администратор',
}


def get_user_role(user):
    if not getattr(user, 'is_authenticated', False):
        return 'guest'

    group_names = {name.lower() for name in user.groups.values_list('name', flat=True)}
    admin_groups = {'admin', 'admins', 'administrator', 'administrators', 'администратор', 'администраторы'}
    manager_groups = {'manager', 'managers', 'менеджер', 'менеджеры'}
    client_groups = {'client', 'clients', 'клиент', 'клиенты'}

    if user.is_superuser or group_names & admin_groups:
        return 'admin'
    if user.is_staff or group_names & manager_groups:
        return 'manager'
    if group_names & client_groups:
        return 'client'
    return 'client'


def has_role(user, *roles):
    return get_user_role(user) in roles


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if get_user_role(request.user) not in roles:
                messages.error(request, 'У вас нет прав для выполнения этого действия.')
                return redirect('products:product_list')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
