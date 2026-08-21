"""话题广场合并进帖子广场：话题变成只有标题的轻量帖。

存量 Topic / TopicComment 全部转成 Post / PostComment，
孤儿话题（创建者已被删）没地方挂作者，只能丢弃。
"""

from django.db import migrations, models


def merge_topics_into_posts(apps, schema_editor):
    Topic = apps.get_model('xueban', 'Topic')
    TopicComment = apps.get_model('xueban', 'TopicComment')
    Post = apps.get_model('xueban', 'Post')
    PostComment = apps.get_model('xueban', 'PostComment')

    id_map = {}
    for huati in Topic.objects.select_related('creator').all():
        if huati.creator_id is None:
            continue
        post = Post.objects.create(
            author_id=huati.creator_id,
            title=huati.title,
            content='',
            category='话题',
            post_type='topic',
            status=huati.status if huati.status in ('pending', 'approved', 'rejected') else 'approved',
        )
        # auto_now_add 会盖掉传入的时间，落库后单独改回来，不然排序全乱
        Post.objects.filter(id=post.id).update(created_at=huati.created_at)
        id_map[huati.id] = post.id

    for pinglun in TopicComment.objects.select_related('topic').all():
        new_post_id = id_map.get(pinglun.topic_id)
        if new_post_id is None:
            continue
        comment = PostComment.objects.create(
            post_id=new_post_id,
            author_id=pinglun.user_id,
            content=pinglun.content,
        )
        PostComment.objects.filter(id=comment.id).update(created_at=pinglun.created_at)

    # comments_count 是落库的冗余计数，迁移完按实际条数刷一遍
    for old_id, new_id in id_map.items():
        count = PostComment.objects.filter(post_id=new_id).count()
        Post.objects.filter(id=new_id).update(comments_count=count)


def unmerge_noop(apps, schema_editor):
    # 合并是单向的，回滚没有意义，留个空函数让 migrate 能倒着跑
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('xueban', '0007_alter_studystat_week_study_hours'),
    ]

    operations = [
        migrations.AddField(
            model_name='post',
            name='post_type',
            field=models.CharField(choices=[('post', '帖子'), ('topic', '话题')], default='post', max_length=10, verbose_name='类型'),
        ),
        migrations.AddField(
            model_name='post',
            name='status',
            field=models.CharField(choices=[('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')], default='approved', max_length=10, verbose_name='状态'),
        ),
        migrations.AlterField(
            model_name='post',
            name='content',
            field=models.TextField(blank=True, default='', verbose_name='内容'),
        ),
        migrations.RunPython(merge_topics_into_posts, unmerge_noop),
        migrations.DeleteModel(name='Topic'),
        migrations.DeleteModel(name='TopicComment'),
    ]
