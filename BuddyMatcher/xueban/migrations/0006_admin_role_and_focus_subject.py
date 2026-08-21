"""用户表加管理员角色和封禁标记，专注记录加学习学科字段。

管理员角色是给管理看板和审核接口鉴权用的，之前所有登录用户都能调
审核接口，这次补上身份区分；学科字段支撑成长轨迹页的学科占比饼图。
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('xueban', '0005_add_focus_record'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[('normal', '普通用户'), ('admin', '管理员')],
                default='normal', max_length=10, verbose_name='账号角色',
            ),
        ),
        migrations.AddField(
            model_name='user',
            name='is_disabled',
            field=models.BooleanField(default=False, verbose_name='是否封禁'),
        ),
        migrations.AddField(
            model_name='focusrecord',
            name='subject',
            field=models.CharField(
                choices=[
                    ('math', '数学'), ('english', '英语'), ('major', '专业课'),
                    ('programming', '编程'), ('other', '其他'),
                ],
                default='other', max_length=20, verbose_name='学习学科',
            ),
        ),
    ]
