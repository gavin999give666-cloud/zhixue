"""聊天模块：私信收发、历史记录、已读标记、最近会话列表。

从老的单文件 views.py 拆出来的聊天部分，响应统一走 helpers，
登录校验也换成了装饰器，函数体比原来清爽了不少。
"""

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import User, ChatMessage, Notification
from .helpers import json_ok, json_fail, parse_json_body
from .decorators import api_login_required


@csrf_exempt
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

        xiaoxi_list = []
        for msg in messages:
            xiaoxi_list.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'receiver_id': msg.receiver_id,
                'content': msg.content,
                'is_read': msg.is_read,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == user_id
            })

        return json_ok('获取成功', messages=xiaoxi_list)
    except Exception as e:
        return json_fail(f'获取聊天消息失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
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

        xiaoxi = ChatMessage.objects.create(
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
            related_id=xiaoxi.id
        )

        return json_ok('消息发送成功', msg={
            'id': xiaoxi.id,
            'sender_id': xiaoxi.sender_id,
            'receiver_id': xiaoxi.receiver_id,
            'content': xiaoxi.content,
            'is_read': xiaoxi.is_read,
            'created_at': xiaoxi.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_mine': True
        })
    except Exception as e:
        return json_fail(f'发送消息失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_recent_conversations(request):
    """汇总当前用户的所有会话列表，带最后一条消息和未读数。

    这个聚合用的是"查两个方向再去重"的笨办法，数据量大了可以
    改成一次 SQL 分组，不过当前项目体量完全没必要折腾。
    """
    user_id = request.session.get('user_id')

    try:
        sent_messages = ChatMessage.objects.filter(sender_id=user_id).values('receiver_id')
        received_messages = ChatMessage.objects.filter(receiver_id=user_id).values('sender_id')

        duifang_ids = set()
        for msg in sent_messages:
            duifang_ids.add(msg['receiver_id'])
        for msg in received_messages:
            duifang_ids.add(msg['sender_id'])

        recent_chats = []
        for duifang_id in duifang_ids:
            try:
                duifang = User.objects.get(id=duifang_id)
                last_message = ChatMessage.objects.filter(
                    sender_id=user_id, receiver_id=duifang_id
                ) | ChatMessage.objects.filter(
                    sender_id=duifang_id, receiver_id=user_id
                )
                last_message = last_message.order_by('-created_at').first()

                unread_count = ChatMessage.objects.filter(
                    sender_id=duifang_id, receiver_id=user_id, is_read=False
                ).count()

                recent_chats.append({
                    'partner_id': duifang.id,
                    'nickname': duifang.nickname,
                    'avatar': duifang.avatar,
                    'status': duifang.status,
                    'last_message': last_message.content if last_message else '',
                    'last_message_time': last_message.created_at.strftime('%Y-%m-%d %H:%M:%S') if last_message else '',
                    'unread_count': unread_count
                })
            except User.DoesNotExist:
                continue

        recent_chats.sort(key=lambda x: x['last_message_time'], reverse=True)

        return json_ok('获取成功', recent_chats=recent_chats)
    except Exception as e:
        return json_fail(f'获取最近聊天失败: {str(e)}')


@csrf_exempt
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
    except Exception as e:
        return json_fail(f'标记消息已读失败: {str(e)}')
