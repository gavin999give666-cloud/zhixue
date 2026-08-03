

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0002_studypartner_studystat_task_topic_delete_article_and_more'),
    ]

    operations = [
        migrations.AlterModelTable(
            name='studypartner',
            table='study_partner',
        ),
        migrations.AlterModelTable(
            name='studystat',
            table='study_stat',
        ),
        migrations.AlterModelTable(
            name='task',
            table='task',
        ),
        migrations.AlterModelTable(
            name='topic',
            table='topic',
        ),
        migrations.AlterModelTable(
            name='user',
            table='user',
        ),
    ]
