

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0011_notification'),
    ]

    operations = [
        migrations.AlterField(
            model_name='user',
            name='daily_upload_points',
            field=models.FloatField(default=0.0, verbose_name='今日上传获得积分'),
        ),
        migrations.AlterField(
            model_name='user',
            name='points',
            field=models.FloatField(default=20.0, verbose_name='积分'),
        ),
    ]
