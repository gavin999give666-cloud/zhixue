"""管理看板 API：平台统计、内容审核、举报处理、用户与帖子管理。

这一组接口全部走 api_admin_required 装饰器，只放管理员进。
早期版本为了演示方便连登录都没拦，后来想想不对劲——审核、重置
密码这种操作的口子不能随便开，正好借这次补全把权限收紧。

页面侧的管理看板（admin_dashboard.html）既有只读统计，也有
话题审核、举报处理、用户管理、帖子管理四个操作区，对应下面的接口。
"""

from django.utils import timezone
from django.views.decorators.http import require_http_methods

from ..models import (
    User, StudyPartner, Group, Post, UploadedFile, Feedback, UserReport,
    Notification,
)
from ..library_data import get_data_overview
from .auth import hash_password
from .decorators import api_admin_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


def _format_time(dt):
    """时间统一格式化成前端可直接展示的字符串，空值兜底。"""
    return dt.strftime('%Y-%m-%d %H:%M:%S') if dt else ''


@require_http_methods(["GET"])
@api_admin_required
def admin_overview(request):
    """平台核心数据统计：用户、搭子、小组、帖子、文件、反馈、待办数量。"""
    try:
        overview = {
            'user_count': User.objects.count(),
            'partner_count': StudyPartner.objects.count(),
            'group_count': Group.objects.count(),
            'post_count': Post.objects.count(),
            'file_count': UploadedFile.objects.count(),
            'feedback_count': Feedback.objects.count(),
            'pending_reports': UserReport.objects.filter(status='pending').count(),
            'pending_topics': Post.objects.filter(post_type='topic', status='pending').count(),
        }
        return json_ok(**overview)
    except Exception:
        return json_fail_safe('获取平台统计数据失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_recent_users(request):
    """最近注册的 10 个用户，按注册时间倒序。"""
    try:
        users = []
        for u in User.objects.order_by('-created_at')[:10]:
            users.append({
                'id': u.id,
                'nickname': u.nickname,
                'phone': u.phone,
                'created_at': _format_time(u.created_at),
            })
        return json_ok(users=users)
    except Exception:
        return json_fail_safe('获取最近注册用户失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_todos(request):
    """待办事项：待处理举报（UserReport status=pending）+ 待审核话题（Post post_type=topic）。"""
    try:
        reports = []
        for r in UserReport.objects.filter(status='pending').select_related('reporter', 'target_user').order_by('-created_at')[:20]:
            reports.append({
                'id': r.id,
                'report_type': r.report_type,
                'report_type_display': r.get_report_type_display(),
                'description': r.description,
                'evidence': r.evidence or '',
                'reporter_nickname': r.reporter.nickname if r.reporter_id else '',
                'target_user_nickname': r.target_user.nickname if r.target_user_id else '',
                'target_user_id': r.target_user_id,
                'created_at': _format_time(r.created_at),
            })

        topics = []
        for t in Post.objects.filter(post_type='topic', status='pending').select_related('author').order_by('-created_at')[:20]:
            topics.append({
                'id': t.id,
                'title': t.title,
                'creator_nickname': t.author.nickname,
                'created_at': _format_time(t.created_at),
            })

        return json_ok(reports=reports, topics=topics)
    except Exception:
        return json_fail_safe('获取待办事项失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_library_stats(request):
    """真实图书馆数据概览：借阅/门禁/预约记录数与覆盖用户数。"""
    try:
        overview = get_data_overview()
        return json_ok(**overview)
    except Exception:
        return json_fail_safe('获取真实数据统计失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def admin_process_report(request):
    """处理举报：resolved=查实处理，dismissed=查无此事驳回。

    处理完给举报人发一条系统通知，让他知道自己的举报没石沉大海。
    顺手提醒管理员：如果查实了，被举报人可以在用户管理里封禁。
    """
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        report_id = data.get('report_id')
        action = data.get('action', '')

        if not report_id or action not in ('resolved', 'dismissed'):
            return json_fail('参数不完整或处理动作不合法')

        try:
            report = UserReport.objects.get(id=report_id)
        except UserReport.DoesNotExist:
            return json_fail('举报记录不存在')

        if report.status != 'pending':
            return json_fail('该举报已处理过，不要重复操作')

        report.status = action
        report.resolved_at = timezone.now()
        report.save()

        action_text = '已查实处理' if action == 'resolved' else '经核实不属实，已驳回'
        Notification.objects.create(
            user_id=report.reporter_id,
            category='system',
            title='举报处理结果',
            content=f'您举报的用户 {report.target_user.nickname}（{report.get_report_type_display()}）：{action_text}',
            icon='system',
            related_id=report.id,
        )

        return json_ok('举报已处理' if action == 'resolved' else '举报已驳回')
    except Exception:
        return json_fail_safe('处理举报失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_user_list(request):
    """用户管理列表：支持按昵称/手机号/学号模糊搜索，带角色和封禁标记。"""
    try:
        keyword = (request.GET.get('keyword') or '').strip()
        queryset = User.objects.all().order_by('-created_at')
        if keyword:
            # 三个字段各查一遍再合并，Q 对象写法反而绕，这样直白
            from django.db.models import Q
            queryset = queryset.filter(
                Q(nickname__icontains=keyword) | Q(phone__icontains=keyword) | Q(student_id__icontains=keyword)
            )

        users = []
        for u in queryset[:50]:
            users.append({
                'id': u.id,
                'nickname': u.nickname,
                'phone': u.phone,
                'college': u.college or '',
                'major': u.major or '',
                'role': u.role,
                'role_display': u.get_role_display(),
                'is_disabled': u.is_disabled,
                'points': u.points,
                'created_at': _format_time(u.created_at),
            })
        return json_ok(users=users, keyword=keyword)
    except Exception:
        return json_fail_safe('获取用户列表失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def admin_reset_user_password(request):
    """管理员重置用户密码。忘了密码又没绑邮箱的同学只能走这条路。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        user_id = data.get('user_id')
        new_password = data.get('new_password', '')

        if not user_id:
            return json_fail('用户ID不能为空')
        if len(new_password) < 6:
            return json_fail('新密码长度不能少于6位')

        try:
            target = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return json_fail('用户不存在')

        # 管理员自己走这个接口改自己的密码容易把演示账号搞乱，直接拦掉
        if target.id == request.session.get('user_id'):
            return json_fail('不能通过这里重置自己的密码，请到个人设置里修改')

        target.password = hash_password(new_password)
        target.save(update_fields=['password'])

        Notification.objects.create(
            user=target,
            category='system',
            title='密码已被重置',
            content='管理员已为您重置登录密码，请使用新密码登录并及时修改。',
            icon='system',
        )
        return json_ok(f'已重置 {target.nickname} 的密码')
    except Exception:
        return json_fail_safe('重置密码失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def admin_toggle_user_disabled(request):
    """封禁/解封用户。封禁后该账号无法再登录，已在线的会话到期自然失效。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        user_id = data.get('user_id')
        if not user_id:
            return json_fail('用户ID不能为空')

        try:
            target = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return json_fail('用户不存在')

        if target.id == request.session.get('user_id'):
            return json_fail('不能封禁自己')

        if target.role == 'admin':
            return json_fail('不能封禁管理员账号')

        target.is_disabled = not target.is_disabled
        target.save(update_fields=['is_disabled'])

        state = '已解封' if not target.is_disabled else '已封禁'
        return json_ok(f'{target.nickname} {state}', is_disabled=target.is_disabled)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_post_list(request):
    """帖子管理列表：最近的帖子带作者信息，供管理端删除违规内容或置顶优质帖。"""
    try:
        posts = []
        for p in Post.objects.select_related('author').order_by('-created_at')[:30]:
            posts.append({
                'id': p.id,
                'title': p.title,
                'category': p.category,
                'author_nickname': p.author.nickname,
                'likes_count': p.likes_count,
                'comments_count': p.comments_count,
                'views_count': p.views_count,
                'is_pinned': p.is_pinned,
                'created_at': _format_time(p.created_at),
            })
        return json_ok(posts=posts)
    except Exception:
        return json_fail_safe('获取帖子列表失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def admin_delete_post(request):
    """删除违规帖子。删之前提示前端做好二次确认，帖子连带评论点赞一起删。"""
    try:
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

        title = post.title
        post.delete()  # 评论和点赞挂在 CASCADE 上，会跟着一起清掉
        return json_ok(f'已删除帖子《{title}》')
    except Exception:
        return json_fail_safe('删除帖子失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def admin_toggle_post_pinned(request):
    """置顶/取消置顶帖子。置顶帖会排在广场最前面。"""
    try:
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

        post.is_pinned = not post.is_pinned
        post.save(update_fields=['is_pinned'])
        state = '已置顶' if post.is_pinned else '已取消置顶'
        return json_ok(f'《{post.title}》{state}', is_pinned=post.is_pinned)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)
