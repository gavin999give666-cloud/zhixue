"""通知中心：查询、标记已读、批量清空。

通知是项目里最"润物细无声"的模块，出问题不会崩，但用户就是会觉得"没动静"。
"""

from django.views.decorators.http import require_http_methods

from ..models import Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


@require_http_methods(["GET"])
@api_login_required
def fetch_notification_inbox(request):
    yonghu_id = request.session['user_id']

    try:
        category = request.GET.get('category', 'all')
        is_read = request.GET.get('is_read', None)

        # 通知只取最近 50 条，真要翻更早的历史还是去翻数据库吧
        tongzhi = Notification.objects.filter(user_id=yonghu_id)

        if category != 'all':
            tongzhi = tongzhi.filter(category=category)

        if is_read is not None:
            tongzhi = tongzhi.filter(is_read=is_read == 'true')

        tongzhi = tongzhi.order_by('-created_at')[:50]

        tongzhi_liebiao = []
        for tz in tongzhi:
            tongzhi_liebiao.append({
                'id': tz.id,
                'category': tz.category,
                'title': tz.title,
                'content': tz.content,
                'icon': tz.icon,
                'is_read': tz.is_read,
                'related_id': tz.related_id,
                'created_at': tz.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        # 未读数单独查一次，方便前端在角标上直接展示
        weidu_shu = Notification.objects.filter(user_id=yonghu_id, is_read=False).count()

        return json_ok('获取通知成功', notifications=tongzhi_liebiao, unread_count=weidu_shu)
    except Exception:
        return json_fail_safe('获取通知失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def mark_notification_read(request):
    yonghu_id = request.session['user_id']

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        tongzhi_id = data.get('notification_id')

        if tongzhi_id:
            tongzhi = Notification.objects.get(id=tongzhi_id, user_id=yonghu_id)
            tongzhi.is_read = True
            tongzhi.save()
        else:
            # 没传 id 就全部标记已读，前端"全部已读"按钮走的就是这个分支
            Notification.objects.filter(user_id=yonghu_id).update(is_read=True)

        return json_ok('操作成功')
    except Notification.DoesNotExist:
        return json_fail('通知不存在')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def clear_notification_inbox(request):
    yonghu_id = request.session['user_id']

    try:
        Notification.objects.filter(user_id=yonghu_id).delete()
        return json_ok('通知已清空')
    except Exception:
        return json_fail_safe('清空通知失败，请稍后重试', exc=True)
