
import os
from django.db import migrations
from django.contrib.auth.hashers import make_password

def create_admin_user(apps, schema_editor):
    User = apps.get_model('accounts', 'User')

    username = os.getenv('DJANGO_ADMIN_USERNAME')
    password = os.getenv('DJANGO_ADMIN_PASSWORD')

    if not username or not password:
        raise RuntimeError(
            "DJANGO_ADMIN_USERNAME and DJANGO_ADMIN_PASSWORD "
            "must be configured."
        )

    if User.objects.using(schema_editor.connection.alias).filter(
        username=username
    ).exists():
        return

    user = User(
        username=username,
        email='',
        role='ADMIN',
        is_staff=True,
        is_superuser=True,
        is_active=True,
    )

    user.password = make_password(password)
    user.save(using=schema_editor.connection.alias)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(
            create_admin_user,
            migrations.RunPython.noop,
        ),
    ]
