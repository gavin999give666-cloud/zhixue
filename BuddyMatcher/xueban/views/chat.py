"""聊天模块：私信收发、历史记录、已读标记、最近会话列表。

从老的单文件 views.py 拆出来的聊天部分，响应统一走 helpers，
登录校验也换成了装饰器，函数体比原来清爽了不少。
"""

from django.db import transaction
from django.db.models import Count, Q, Subquery, OuterRef
from django.views.decorators.http import require_http_methods

from ..models import User, ChatMessage, Notification
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body
from .decorators import api_login_required


@require_http_methods(["GET"])
@api_login_required
def fetch_chat_history(request, partner_id):
    """拉取与某个搭子的完整聊天记录，按时间正序。

    当初设计是双向消息一把梭，sender 和 receiver 两个方向都查出来
    再排序，避免前端自己拼两段列表，后来 AI 回复也复用了这套查法。
    """
    user_id = request.session.get('user_id')
    try:
        messages = ChatMessage.objects.filter(
            sender_id=user_id, receiver_id=partner_id
        ) | ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id
        )
        messages = messages.order_by('created_at')

        message_list = []
        for msg in messages:
            message_list.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'receiver_id': msg.receiver_id,
                'content': msg.content,
                'is_read': msg.is_read,
                'is_ai': msg.is_ai,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == user_id
            })

        return json_ok('获取成功', messages=message_list)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
@transaction.atomic
def send_chat_message(request):
    """给搭子发一条私信，顺手生成一条站内通知。

    发消息和写通知当时没有包事务，想着私信真丢了顶多漏条提醒，
    不值得为这个上 atomic，就一直留着了。
    """
    user_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('发送消息失败: 请求体格式错误')
        receiver_id = data.get('receiver_id')
        content = data.get('content', '')

        if not receiver_id:
            return json_fail('接收者ID不能为空')

        if not content:
            return json_fail('消息内容不能为空')

        message = ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=receiver_id,
            content=content
        )

        sender = User.objects.get(id=user_id)
        receiver = User.objects.get(id=receiver_id)
        Notification.objects.create(
            user_id=receiver_id,
            category='message',
            icon='💬',
            title=f'{sender.nickname} 给你留言了',
            content=content[:50] + ('...' if len(content) > 50 else ''),
            related_id=message.id
        )

        return json_ok('消息发送成功', msg={
            'id': message.id,
            'sender_id': message.sender_id,
            'receiver_id': message.receiver_id,
            'content': message.content,
            'is_read': message.is_read,
            'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_mine': True
        })
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_recent_conversations(request):
    """汇总当前用户的所有会话列表，带最后一条消息和未读数。

    优化后用批量查询 + 子查询标注替代逐个循环，N 个伙伴从 3N+1 次查询降到 3 次：
    查询1/2 取伙伴 ID，查询3 用 Subquery 一次拿回伙伴信息、最后消息、未读数。
    """
    user_id = request.session.get('user_id')

    try:
        # 查询1+2：获取所有会话伙伴的 ID（合并发送和接收方向）
        sent_ids = ChatMessage.objects.filter(
            sender_id=user_id
        ).values_list('receiver_id', flat=True)
        received_ids = ChatMessage.objects.filter(
            receiver_id=user_id
        ).values_list('sender_id', flat=True)
        partner_ids = set(list(sent_ids) + list(received_ids))

        if not partner_ids:
            return json_ok('', recent_chats=[])

        # 查询3：一次获取所有伙伴信息，并用子查询标注最后消息内容和时间
        last_msg_qs = ChatMessage.objects.filter(
            Q(sender_id=user_id, receiver_id=OuterRef('id')) |
            Q(sender_id=OuterRef('id'), receiver_id=user_id)
        ).order_by('-created_at')

        # 未读数子查询：统计每个伙伴发给当前用户的未读消息数
        unread_qs = ChatMessage.objects.filter(
            sender_id=OuterRef('id'), receiver_id=user_id, is_read=False
        ).values('sender_id').annotate(cnt=Count('id')).values('cnt')

        partners = User.objects.filter(id__in=partner_ids).annotate(
            last_message_content=Subquery(last_msg_qs.values('content')[:1]),
            last_message_time=Subquery(last_msg_qs.values('created_at')[:1]),
            unread_count=Subquery(unread_qs[:1]),
        ).values(
            'id', 'nickname', 'avatar', 'status',
            'last_message_content', 'last_message_time', 'unread_count'
        )

        recent_chats = []
        for p in partners:
            last_time = p.get('last_message_time')
            recent_chats.append({
                'partner_id': p['id'],
                'nickname': p['nickname'],
                'avatar': p['avatar'],
                'status': p['status'],
                'last_message': p.get('last_message_content') or '',
                'last_message_time': last_time.strftime('%Y-%m-%d %H:%M:%S') if last_time else '',
                'unread_count': p.get('unread_count') or 0
            })

        recent_chats.sort(key=lambda x: x['last_message_time'], reverse=True)

        return json_ok('', recent_chats=recent_chats)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def mark_chat_read(request):
    """把和某个搭子的未读消息全部标记为已读。

    已读这里用的批量 update 而不是逐条 save，最早是 save 循环，
    一条条触发信号太慢，改成 update 一次搞定。
    """
    user_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('标记消息已读失败: 请求体格式错误')
        partner_id = data.get('partner_id')

        if not partner_id:
            return json_fail('伙伴ID不能为空')

        ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id, is_read=False
        ).update(is_read=True)

        return json_ok('消息已标记为已读')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)
