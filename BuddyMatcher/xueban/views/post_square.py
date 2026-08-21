"""帖子广场：发帖、列表、详情、评论、点赞。

话题广场合并进来之后话题就是只有标题的轻量帖（post_type='topic'），
审核、热榜、参与奖励的逻辑都收在这个文件里，不再单开一个广场。
"""

from django.db import models, transaction
from django.db.models import Count
from django.views.decorators.http import require_http_methods

from ..models import Post, PostComment, PostLike, User, UserBlock, Notification
from .decorators import api_login_required, api_admin_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


def _participants(post_id):
    """话题参与人数 = 去重后的评论人数，不落库实时算，免得又多一个要维护的计数。"""
    return PostComment.objects.filter(post_id=post_id).values('author_id').distinct().count()


@require_http_methods(["GET"])
@api_login_required
def fetch_post_feed(request):
    """获取帖子列表（帖子 + 已过审话题混排），支持分页。"""
    try:
        user_id = request.session.get('user_id')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))
        category = request.GET.get('category', '')

        page = max(1, page)
        page_size = min(max(1, page_size), 50)

        # 待审/被拒的话题只有管理端待办里能看到，列表里一律只放已过审的
        queryset = Post.objects.select_related('author').filter(status='approved')
        if category:
            queryset = queryset.filter(category=category)

        # 拉黑的人帖子不再出现在自己的列表里，不然拉黑就白拉了
        blocked_ids = UserBlock.objects.filter(
            blocker_id=user_id
        ).values_list('blocked_id', flat=True)
        queryset = queryset.exclude(author_id__in=blocked_ids)

        total = queryset.count()
        offset = (page - 1) * page_size
        posts = queryset[offset:offset + page_size]

        post_list = []
        for post in posts:
            item = {
                'id': post.id,
                'author_id': post.author.id,
                'author_nickname': post.author.nickname,
                'author_avatar': post.author.avatar,
                'title': post.title,
                'content': post.content[:200],
                'category': post.category,
                'post_type': post.post_type,
                'likes_count': post.likes_count,
                'comments_count': post.comments_count,
                'views_count': post.views_count,
                'is_pinned': post.is_pinned,
                'created_at': post.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            }
            if post.post_type == 'topic':
                item['participants'] = _participants(post.id)
            post_list.append(item)

        return json_ok('', posts=post_list, total=total, page=page, page_size=page_size)
    except Exception:
        return json_fail_safe('获取帖子列表失败', exc=True)


@require_http_methods(["POST"])
@api_login_required
def create_post(request):
    """发布新帖子。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        category = data.get('category', '分享')

        if not title or not content:
            return json_fail('标题和内容不能为空')

        if len(title) > 200:
            return json_fail('标题不能超过200字')

        with transaction.atomic():
            post = Post.objects.create(
                author_id=user_id,
                title=title,
                content=content,
                category=category,
            )

        return json_ok('发布成功', post={
            'id': post.id,
            'title': post.title,
            'content': post.content,
            'category': post.category,
            'created_at': post.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        })
    except Exception:
        return json_fail_safe('发布帖子失败', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_post_detail(request, post_id):
    """获取帖子详情（含评论），话题和普通帖走同一个详情。"""
    try:
        post = Post.objects.select_related('author').get(id=post_id)

        # 话题要过审才对外可见，被拒和待审的详情页直接当不存在
        if post.post_type == 'topic' and post.status != 'approved':
            return json_fail('帖子不存在')

        post.views_count += 1
        post.save(update_fields=['views_count'])

        comments = PostComment.objects.filter(post_id=post_id).select_related('author', 'parent')
        comment_list = []
        for comment in comments:
            comment_list.append({
                'id': comment.id,
                'author_id': comment.author.id,
                'author_nickname': comment.author.nickname,
                'author_avatar': comment.author.avatar,
                'content': comment.content,
                'parent_id': comment.parent_id,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            })

        user_id = request.session.get('user_id')
        has_liked = PostLike.objects.filter(post_id=post_id, user_id=user_id).exists()

        return json_ok('', post={
            'id': post.id,
            'author_id': post.author.id,
            'author_nickname': post.author.nickname,
            'author_avatar': post.author.avatar,
            'title': post.title,
            'content': post.content,
            'category': post.category,
            'post_type': post.post_type,
            'participants': _participants(post.id) if post.post_type == 'topic' else None,
            'likes_count': post.likes_count,
            'comments_count': post.comments_count,
            'views_count': post.views_count,
            'has_liked': has_liked,
            'created_at': post.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }, comments=comment_list)
    except Post.DoesNotExist:
        return json_fail('帖子不存在')
    except Exception:
        return json_fail_safe('获取帖子详情失败', exc=True)


@require_http_methods(["POST"])
@api_login_required
def create_post_comment(request):
    """发表帖子评论。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        post_id = data.get('post_id')
        content = data.get('content', '').strip()
        parent_id = data.get('parent_id')

        if not post_id or not content:
            return json_fail('帖子和评论内容不能为空')

        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return json_fail('帖子不存在')

        # 话题详情只放已过审的，评论入口同样拦掉
        if post.post_type == 'topic' and post.status != 'approved':
            return json_fail('帖子不存在')

        # 话题第一次参与奖 2 积分；以前是每条评论都给，刷分太容易，改成只认首次
        first_join = not PostComment.objects.filter(
            post_id=post_id, author_id=user_id
        ).exists()
        reward = 2 if (post.post_type == 'topic' and first_join) else 0

        with transaction.atomic():
            comment = PostComment.objects.create(
                post_id=post_id,
                author_id=user_id,
                content=content,
                parent_id=parent_id,
            )
            post.comments_count += 1
            post.save(update_fields=['comments_count'])
            if reward:
                User.objects.filter(id=user_id).update(points=models.F('points') + reward)

        message = f'评论成功，获得 {reward} 积分' if reward else '评论成功'
        return json_ok(message, comment={
            'id': comment.id,
            'author_id': comment.author_id,
            'content': comment.content,
            'parent_id': comment.parent_id,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        })
    except Exception:
        return json_fail_safe('评论失败', exc=True)


@require_http_methods(["POST"])
@api_login_required
def toggle_post_like(request):
    """点赞/取消点赞帖子。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        post_id = data.get('post_id')
        if not post_id:
            return json_fail('帖子ID不能为空')

        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return json_fail('帖子不存在')

        with transaction.atomic():
            existing = PostLike.objects.filter(post_id=post_id, user_id=user_id).first()
            if existing:
                existing.delete()
                post.likes_count = max(0, post.likes_count - 1)
                post.save(update_fields=['likes_count'])
                return json_ok('已取消点赞', liked=False, likes_count=post.likes_count)
            else:
                PostLike.objects.create(post_id=post_id, user_id=user_id)
                post.likes_count += 1
                post.save(update_fields=['likes_count'])
                return json_ok('点赞成功', liked=True, likes_count=post.likes_count)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["DELETE", "POST"])
@api_login_required
def delete_post(request, post_id):
    """删除自己的帖子，管理员也可以删（违规内容）。

    评论、点赞挂在 CASCADE 外键上，删主帖会连带清掉，
    这里只删 Post 一条记录即可。
    """
    try:
        user_id = request.session.get('user_id')
        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return json_fail('帖子不存在')

        # 作者本人或管理员才能删，别人动不了
        is_author = post.author_id == user_id
        is_admin = User.objects.filter(id=user_id, role='admin').exists()
        if not (is_author or is_admin):
            return json_fail('只能删除自己的帖子')

        title = post.title
        post.delete()
        return json_ok(f'已删除帖子《{title}》')
    except Exception:
        return json_fail_safe('删除帖子失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_topic_board(request):
    """热门话题榜：已过审话题按参与人数倒序取前 5。"""
    try:
        queryset = (
            Post.objects.filter(post_type='topic', status='approved')
            .annotate(participants=Count('comments__author', distinct=True))
            .order_by('-participants', '-created_at')[:5]
        )

        topics = []
        rank = 1
        for huati in queryset:
            topics.append({
                'id': huati.id,
                'title': huati.title,
                'participant_count': huati.participants,
                'rank': rank
            })
            rank += 1

        return json_ok(topics=topics)
    except Exception:
        return json_fail_safe('获取话题失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def publish_topic(request):
    """发话题：只要一个不超过 15 字的标题，先审后展。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        biaoti = data.get('title', '').strip()

        if not biaoti:
            return json_fail('话题标题不能为空')

        if len(biaoti) > 15:
            return json_fail('话题标题不能超过15个字')

        Post.objects.create(
            author_id=user_id,
            title=biaoti,
            content='',
            category='话题',
            post_type='topic',
            status='pending'
        )

        return json_ok('话题已提交，等待管理员审核')
    except Exception:
        return json_fail_safe('创建话题失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def fetch_pending_topics(request):
    """管理端待办：待审核话题，按提交时间倒序。"""
    try:
        huati_list = Post.objects.filter(
            post_type='topic', status='pending'
        ).select_related('author').order_by('-created_at')

        topics = []
        for huati in huati_list:
            topics.append({
                'id': huati.id,
                'title': huati.title,
                'creator_nickname': huati.author.nickname,
                'created_at': huati.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok(topics=topics)
    except Exception:
        return json_fail_safe('获取待审核话题失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def approve_topic(request):
    """话题过审：pending → approved，状态一改就进热榜候选。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        topic_id = data.get('topic_id')

        if not topic_id:
            return json_fail('话题ID不能为空')

        huati = Post.objects.get(id=topic_id, post_type='topic', status='pending')
        huati.status = 'approved'
        huati.save(update_fields=['status'])

        # 通知发布者审核结果，不然用户提交完只能干等
        Notification.objects.create(
            user_id=huati.author_id,
            category='interaction',
            title='话题审核通过',
            content=f'您发起的话题「{huati.title}」已通过审核，现在可以在帖子广场的热门话题榜看到它了',
            icon='interaction',
            related_id=huati.id,
        )

        return json_ok('话题已审核通过')
    except Post.DoesNotExist:
        return json_fail('话题不存在或已审核')
    except Exception:
        return json_fail_safe('审核话题失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def reject_topic(request):
    """话题拒绝：pending → rejected，跟通过只差一个状态值。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        topic_id = data.get('topic_id')

        if not topic_id:
            return json_fail('话题ID不能为空')

        huati = Post.objects.get(id=topic_id, post_type='topic', status='pending')
        huati.status = 'rejected'
        huati.save(update_fields=['status'])

        # 拒绝也要说一声，写明原因方便用户修改后重新提交
        Notification.objects.create(
            user_id=huati.author_id,
            category='interaction',
            title='话题未通过审核',
            content=f'您发起的话题「{huati.title}」未通过审核，可能是标题重复或内容不适合展示，可修改后重新提交',
            icon='interaction',
            related_id=huati.id,
        )

        return json_ok('话题已拒绝')
    except Post.DoesNotExist:
        return json_fail('话题不存在或已审核')
    except Exception:
        return json_fail_safe('审核话题失败，请稍后重试', exc=True)
