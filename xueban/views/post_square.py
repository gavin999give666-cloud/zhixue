"""帖子广场：发帖、列表、详情、评论、点赞。"""

from django.db import transaction
from django.views.decorators.http import require_http_methods

from ..models import Post, PostComment, PostLike, User
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


@require_http_methods(["GET"])
@api_login_required
def fetch_post_feed(request):
    """获取帖子列表，支持分页。"""
    try:
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))
        category = request.GET.get('category', '')

        page = max(1, page)
        page_size = min(max(1, page_size), 50)

        queryset = Post.objects.select_related('author').all()
        if category:
            queryset = queryset.filter(category=category)

        total = queryset.count()
        offset = (page - 1) * page_size
        posts = queryset[offset:offset + page_size]

        post_list = []
        for post in posts:
            post_list.append({
                'id': post.id,
                'author_id': post.author.id,
                'author_nickname': post.author.nickname,
                'author_avatar': post.author.avatar,
                'title': post.title,
                'content': post.content[:200],
                'category': post.category,
                'likes_count': post.likes_count,
                'comments_count': post.comments_count,
                'views_count': post.views_count,
                'is_pinned': post.is_pinned,
                'created_at': post.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            })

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
    """获取帖子详情（含评论）。"""
    try:
        post = Post.objects.select_related('author').get(id=post_id)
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

        with transaction.atomic():
            comment = PostComment.objects.create(
                post_id=post_id,
                author_id=user_id,
                content=content,
                parent_id=parent_id,
            )
            post.comments_count += 1
            post.save(update_fields=['comments_count'])

        return json_ok('评论成功', comment={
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
