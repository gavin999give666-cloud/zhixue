

from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Article',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=100)),
                ('content', models.TextField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nickname', models.CharField(max_length=50, verbose_name='用户昵称')),
                ('email', models.EmailField(blank=True, max_length=254, null=True, verbose_name='注册邮箱')),
                ('password', models.CharField(max_length=128, verbose_name='登录密码')),
                ('phone', models.CharField(max_length=20, unique=True, verbose_name='手机号')),
                ('student_id', models.CharField(blank=True, max_length=50, null=True, verbose_name='学号')),
                ('real_name', models.CharField(blank=True, max_length=50, null=True, verbose_name='真实姓名')),
                ('is_verified', models.BooleanField(default=False, verbose_name='是否认证')),
                ('major', models.CharField(blank=True, max_length=100, null=True, verbose_name='专业')),
                ('college', models.CharField(blank=True, max_length=100, null=True, verbose_name='学院')),
                ('study_time_type', models.CharField(blank=True, choices=[('early', '早起型'), ('night', '夜猫子型'), ('flexible', '灵活型')], max_length=20, null=True, verbose_name='学习时间类型')),
                ('study_pace', models.CharField(blank=True, choices=[('high', '高频'), ('stable', '稳定'), ('flexible', '弹性')], max_length=20, null=True, verbose_name='偏好学习节奏')),
                ('current_goal', models.CharField(blank=True, choices=[('exam', '期末冲刺'), ('postgraduate', '考研'), ('certificate', '考证'), ('interest', '兴趣学习'), ('other', '其他')], max_length=20, null=True, verbose_name='当下目标')),
                ('daily_study_duration', models.CharField(blank=True, choices=[('1', '<1小时'), ('2', '1-2小时'), ('3', '2-4小时'), ('4', '4-6小时'), ('5', '>6小时')], max_length=10, null=True, verbose_name='每日平均自习时长')),
                ('mbti', models.CharField(blank=True, choices=[('INTJ', 'INTJ'), ('INTP', 'INTP'), ('ENTJ', 'ENTJ'), ('ENTP', 'ENTP'), ('INFJ', 'INFJ'), ('INFP', 'INFP'), ('ENFJ', 'ENFJ'), ('ENFP', 'ENFP'), ('ISTJ', 'ISTJ'), ('ISFJ', 'ISFJ'), ('ESTJ', 'ESTJ'), ('ESFJ', 'ESFJ'), ('ISTP', 'ISTP'), ('ISFP', 'ISFP'), ('ESTP', 'ESTP'), ('ESFP', 'ESFP')], max_length=4, null=True, verbose_name='MBTI')),
                ('future_plan', models.CharField(blank=True, choices=[('postgraduate', '考研'), ('job', '就业'), ('abroad', '出国'), ('startup', '创业'), ('undecided', '待定')], max_length=20, null=True, verbose_name='未来打算')),
                ('status', models.CharField(choices=[('studying', '学习中'), ('final', '期末冲刺'), ('resting', '休息中')], default='studying', max_length=20, verbose_name='当前状态')),
                ('avatar', models.TextField(blank=True, null=True, verbose_name='头像(base64)')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='注册时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '用户',
                'verbose_name_plural': '用户',
            },
        ),
    ]
