

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0015_user_friend_only_user_is_hidden'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='library_data_enabled',
            field=models.BooleanField(default=True, verbose_name='参加高安全社交计划'),
        ),
    ]
