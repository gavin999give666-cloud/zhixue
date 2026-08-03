

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='StudyPartner',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('match_rate', models.IntegerField(default=0, verbose_name='匹配度')),
                ('status', models.CharField(choices=[('pending', '待处理'), ('accepted', '已接受'), ('rejected', '已拒绝')], default='pending', max_length=10, verbose_name='状态')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '学习伙伴',
                'verbose_name_plural': '学习伙伴',
            },
        ),
        migrations.CreateModel(
            name='StudyStat',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('week_study_hours', models.IntegerField(default=0, verbose_name='本周学习时长')),
                ('completed_tasks', models.IntegerField(default=0, verbose_name='完成任务数')),
                ('consecutive_checkins', models.IntegerField(default=0, verbose_name='连续打卡')),
                ('partner_interactions', models.IntegerField(default=0, verbose_name='伙伴互动')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '学习统计',
                'verbose_name_plural': '学习统计',
            },
        ),
        migrations.CreateModel(
            name='Task',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='任务名称')),
                ('is_completed', models.BooleanField(default=False, verbose_name='是否完成')),
                ('repeat_type', models.CharField(choices=[('daily', '每日'), ('once', '单次')], default='once', max_length=10, verbose_name='重复类型')),
                ('repeat_interval', models.IntegerField(default=1, verbose_name='重复间隔')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '任务',
                'verbose_name_plural': '任务',
            },
        ),
        migrations.CreateModel(
            name='Topic',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=100, verbose_name='话题标题')),
                ('participant_count', models.IntegerField(default=0, verbose_name='参与人数')),
                ('topic_rank', models.IntegerField(default=0, verbose_name='排名')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '话题',
                'verbose_name_plural': '话题',
            },
        ),
        migrations.DeleteModel(
            name='Article',
        ),
        migrations.RemoveField(
            model_name='user',
            name='email',
        ),
        migrations.AlterField(
            model_name='user',
            name='avatar',
            field=models.CharField(blank=True, max_length=255, null=True, verbose_name='头像URL'),
        ),
        migrations.AlterField(
            model_name='user',
            name='college',
            field=models.CharField(blank=True, max_length=50, null=True, verbose_name='学院'),
        ),
        migrations.AlterField(
            model_name='user',
            name='major',
            field=models.CharField(blank=True, max_length=50, null=True, verbose_name='专业'),
        ),
        migrations.AlterField(
            model_name='user',
            name='nickname',
            field=models.CharField(max_length=20, verbose_name='用户昵称'),
        ),
        migrations.AlterField(
            model_name='user',
            name='phone',
            field=models.CharField(max_length=11, unique=True, verbose_name='手机号'),
        ),
        migrations.AlterField(
            model_name='user',
            name='status',
            field=models.CharField(blank=True, max_length=50, null=True, verbose_name='当前状态'),
        ),
        migrations.AlterField(
            model_name='user',
            name='student_id',
            field=models.CharField(blank=True, max_length=20, null=True, verbose_name='学号'),
        ),
        migrations.AddField(
            model_name='studypartner',
            name='partner',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='received_partner_requests', to='myapp.user', verbose_name='目标用户'),
        ),
        migrations.AddField(
            model_name='studypartner',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='sent_partner_requests', to='myapp.user', verbose_name='发起用户'),
        ),
        migrations.AddField(
            model_name='studystat',
            name='user',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, to='myapp.user', verbose_name='用户'),
        ),
        migrations.AddField(
            model_name='task',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='myapp.user', verbose_name='用户'),
        ),
        migrations.AlterUniqueTogether(
            name='studypartner',
            unique_together={('user', 'partner')},
        ),
    ]
