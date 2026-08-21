"""用户举报与拉黑功能。"""

from django.views.decorators.http import require_http_methods

from ..models import UserReport, UserBlock, User, StudyPartner, ChatMessage
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


@require_http_methods(["POST"])
@api_login_required
def report_user(request):
    """举报用户。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        target_user_id = data.get('target_user_id')
        report_type = data.get('report_type', 'other')
        description = data.get('description', '').strip()
        evidence = data.get('evidence', '')

        if not target_user_id or not description:
            return json_fail('被举报用户和描述不能为空')

        if not User.objects.filter(id=target_user_id).exists():
            return json_fail('被举报用户不存在')

        if int(target_user_id) == int(user_id):
            return json_fail('不能举报自己')

        report = UserReport.objects.create(
            reporter_id=user_id,
            target_user_id=target_user_id,
            report_type=report_type,
            description=description,
            evidence=evidence,
        )

        return json_ok('举报已提交，管理员将尽快处理', report_id=report.id)
    except Exception:
        return json_fail_safe('举报失败', exc=True)


@require_http_methods(["POST"])
@api_login_required
def block_user(request):
    """拉黑用户。"""
    try:
        user_id = request.session.get('user_id')
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        target_user_id = data.get('target_user_id')
        if not target_user_id:
            return json_fail('目标用户ID不能为空')

        if int(target_user_id) == int(user_id):
            return json_fail('不能拉黑自己')

        existing = UserBlock.objects.filter(blocker_id=user_id, blocked_id=target_user_id).first()
        if existing:
            existing.delete()
            return json_ok('已取消拉黑', blocked=False)
        else:
            UserBlock.objects.create(blocker_id=user_id, blocked_id=target_user_id)
            return json_ok('已拉黑', blocked=True)
    except Exception:
        return json_fail_safe('操作失败', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_blocked_users(request):
    """获取拉黑列表。"""
    try:
        user_id = request.session.get('user_id')
        blocks = UserBlock.objects.filter(blocker_id=user_id).select_related('blocked')
        block_list = []
        for block in blocks:
            block_list.append({
                'id': block.id,
                'user_id': block.blocked.id,
                'nickname': block.blocked.nickname,
                'avatar': block.blocked.avatar,
                'created_at': block.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            })
        return json_ok('', blocked_users=block_list)
    except Exception:
        return json_fail_safe('获取拉黑列表失败', exc=True)
