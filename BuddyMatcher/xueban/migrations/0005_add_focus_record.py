"""新增 FocusRecord 模型，记录每次专注学习会话。"""

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('xueban', '0004_add_dnd_and_profile_visibility'),
    ]

    operations = [
        migrations.CreateModel(
            name='FocusRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('duration_minutes', models.IntegerField(default=0, verbose_name='专注时长(分钟)')),
                ('status', models.CharField(choices=[('completed', '已完成'), ('cancelled', '已取消')], default='completed', max_length=20, verbose_name='状态')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('user', models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name='focus_records', to='xueban.user', verbose_name='用户')),
            ],
            options={
                'verbose_name': '专注记录',
                'verbose_name_plural': '专注记录',
                'db_table': 'focus_record',
                'ordering': ['-created_at'],
            },
        ),
    ]
