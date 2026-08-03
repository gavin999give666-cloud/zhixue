

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0014_alter_notification_category'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='friend_only',
            field=models.BooleanField(default=False, verbose_name='仅好友可见'),
        ),
        migrations.AddField(
            model_name='user',
            name='is_hidden',
            field=models.BooleanField(default=False, verbose_name='隐身模式'),
        ),
    ]
