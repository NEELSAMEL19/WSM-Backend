from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_user_is_demo'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='user',
            name='is_demo',
        ),
    ]
