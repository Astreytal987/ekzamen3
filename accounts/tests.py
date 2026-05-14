from django.contrib.auth.models import AnonymousUser, Group, User
from django.test import TestCase

from .roles import get_user_role


class RoleTests(TestCase):
    def test_anonymous_user_is_guest(self):
        self.assertEqual(get_user_role(AnonymousUser()), 'guest')

    def test_superuser_is_admin(self):
        user = User.objects.create_superuser(username='admin', password='pass')
        self.assertEqual(get_user_role(user), 'admin')

    def test_group_roles_are_detected(self):
        manager_group, created = Group.objects.get_or_create(name='Менеджеры')
        client_group, created = Group.objects.get_or_create(name='Клиенты')
        manager = User.objects.create_user(username='manager', password='pass')
        client = User.objects.create_user(username='client', password='pass')
        manager.groups.add(manager_group)
        client.groups.add(client_group)

        self.assertEqual(get_user_role(manager), 'manager')
        self.assertEqual(get_user_role(client), 'client')

    def test_authenticated_user_without_group_is_client(self):
        user = User.objects.create_user(username='user', password='pass')
        self.assertEqual(get_user_role(user), 'client')
