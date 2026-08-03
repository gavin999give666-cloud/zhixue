

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0013_topic_status_topiccomment'),
    ]

    operations = [
        migrations.AlterField(
            model_name='notification',
            name='category',
            field=models.CharField(choices=[('invite', '邀请通知'), ('group', '小组通知'), ('message', '留言通知'), ('gift', '积分通知'), ('upload', '上传通知'), ('focus', '专注通知'), ('system', '系统通知'), ('course', '课程通知'), ('interaction', '互动通知')], max_length=20, verbose_name='通知类型'),
        ),
    ]
