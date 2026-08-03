

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0008_alter_user_avatar'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='partner_score',
            field=models.FloatField(default=0.0, verbose_name='搭子评分'),
        ),
        migrations.AddField(
            model_name='user',
            name='points',
            field=models.IntegerField(default=100, verbose_name='积分'),
        ),
    ]
