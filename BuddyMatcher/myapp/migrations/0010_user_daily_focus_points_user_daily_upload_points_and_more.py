

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0009_user_partner_score_user_points'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='daily_focus_points',
            field=models.FloatField(default=0.0, verbose_name='今日专注获得积分'),
        ),
        migrations.AddField(
            model_name='user',
            name='daily_upload_points',
            field=models.IntegerField(default=0, verbose_name='今日上传获得积分'),
        ),
        migrations.AddField(
            model_name='user',
            name='last_points_update',
            field=models.DateField(blank=True, null=True, verbose_name='最后积分更新日期'),
        ),
        migrations.AlterField(
            model_name='user',
            name='points',
            field=models.IntegerField(default=20, verbose_name='积分'),
        ),
    ]
