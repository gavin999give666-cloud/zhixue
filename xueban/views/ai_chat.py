"""AI 搭子聊天：调千问大模型模拟搭子回话。

以前 API Key 直接写死在 views.py 里，拆出来的时候顺手改成
读 settings 配置，环境变量可以覆盖，免得 Key 泄露在代码里。
"""

import logging

from django.conf import settings
from django.views.decorators.http import require_http_methods
from openai import OpenAI

from ..models import User, ChatMessage
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body
from .decorators import api_login_required

logger = logging.getLogger(__name__)


def call_qianwen_api(prompt):
    client = OpenAI(
        api_key=settings.QIANWEN_API_KEY,
        base_url=settings.QIANWEN_BASE_URL,
    )

    try:
        huiying = client.chat.completions.create(
            model=settings.QIANWEN_MODEL,
            messages=[{"role": "user", "content": prompt}]
        )
        return huiying.choices[0].message.content
    except Exception:
        logger.exception('AI请求异常')
        return 'AI暂时无法回复，请稍后再试'


@require_http_methods(["POST"])
@api_login_required
def ask_ai_assistant(request):
    """给搭子发消息并让 AI 替搭子回一句，消息都落在会话里。

    用户消息存一条，AI 回复存一条且直接标记已读，这样聊天列表
    里不会因为 AI 消息冒出红点，当初是特意这么处理的。
    """
    user_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('发送消息失败: 请求体格式错误')
        partner_id = data.get('partner_id')
        content = data.get('content', '')

        if not partner_id:
            return json_fail('伙伴ID不能为空')

        if not content:
            return json_fail('消息内容不能为空')

        user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=partner_id,
            content=content
        )

        ai_response = call_qianwen_api(content)

        # AI 回复要以搭子的身份发回来，sender 是 partner，receiver 是 user
        ChatMessage.objects.create(
            sender_id=partner_id,
            receiver_id=user_id,
            content=f'🤖 {ai_response}',
            is_read=True
        )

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
                'is_mine': msg.sender_id == user_id,
                'is_ai': msg.content.startswith('🤖 ')
            })

        return json_ok('消息发送成功', messages=xiaoxi_list)
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)
