from django.db import migrations


def create_role_groups(apps, schema_editor):
    group = apps.get_model('auth', 'Group')
    for name in ('Клиенты', 'Менеджеры', 'Администраторы'):
        group.objects.get_or_create(name=name)


def delete_role_groups(apps, schema_editor):
    group = apps.get_model('auth', 'Group')
    group.objects.filter(name__in=('Клиенты', 'Менеджеры', 'Администраторы')).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_role_groups, delete_role_groups),
    ]
