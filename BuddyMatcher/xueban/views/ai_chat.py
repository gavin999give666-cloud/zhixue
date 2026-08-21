"""AI 助理：聊天里 @AI 召唤助理解答问题。

设计初衷是同学和搭子聊天卡壳的时候，@一下 AI 当场问，回答落回同一条
会话里两个人都看得见。早期版本搞过一个"AI 自动回复"开关，开了之后
所有消息都让 AI 冒充搭子回话，想想挺吓人的，砍掉了，只留显式 @。

接口参数优先级：管理后台存的 SystemConfig > settings（环境变量）。
"""

import logging

from django.conf import settings
from django.views.decorators.http import require_http_methods
from openai import OpenAI

from ..models import SystemConfig, User, ChatMessage
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body
from .decorators import api_login_required, api_admin_required

logger = logging.getLogger(__name__)

AI_CONFIG_KEYS = ('ai_api_key', 'ai_base_url', 'ai_model', 'ai_enabled')


def _get_ai_settings():
    """取 AI 接口配置：DB 里存了就用 DB 的，没存回落到环境变量。"""
    peizhi = {key: '' for key in AI_CONFIG_KEYS}
    for item in SystemConfig.objects.filter(key__in=AI_CONFIG_KEYS):
        peizhi[item.key] = item.value

    api_key = peizhi['ai_api_key'] or settings.QIANWEN_API_KEY
    base_url = peizhi['ai_base_url'] or settings.QIANWEN_BASE_URL
    model = peizhi['ai_model'] or settings.QIANWEN_MODEL
    # enabled 只认 DB 里的开关，没配置过默认开（毕竟 key 配了就该能用）
    enabled = peizhi['ai_enabled'] != 'false'
    return {
        'api_key': api_key,
        'base_url': base_url,
        'model': model,
        'enabled': enabled,
        'configured': bool(api_key),
    }


def call_qianwen_api(question, chat_context=''):
    """问大模型，带最近的聊天记录当上下文，答得能接上前后文。"""
    cfg = _get_ai_settings()
    if not cfg['configured']:
        return None, 'AI助理暂未开通，请联系管理员配置接口'

    system_prompt = (
        '你是"挚学"大学生学习搭子平台里的AI学习助理，同学们在和搭子聊天时@你请教问题。'
        '回答要简洁（200字以内）、口语化，能直接解决对方的问题；'
        '涉及学习规划、知识点、资源推荐时给出具体可操作的建议。'
    )
    user_prompt = f'最近两人的聊天记录：\n{chat_context}\n\n同学现在@你提问：{question}'

    client = OpenAI(api_key=cfg['api_key'], base_url=cfg['base_url'])
    try:
        huiying = client.chat.completions.create(
            model=cfg['model'],
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ]
        )
        return huiying.choices[0].message.content, None
    except Exception:
        logger.exception('AI请求异常')
        return None, 'AI助理暂时开小差了，请稍后再试'


def _strip_ai_mention(content):
    """剥掉开头的 @AI 标记，剩下的问题拿去问模型。"""
    lowered = content.lower()
    if lowered.startswith('@ai'):
        rest = content[3:].lstrip()
        # 有人写 @AI：xxx，顺手把冒号也去了
        if rest.startswith('：') or rest.startswith(':'):
            rest = rest[1:].lstrip()
        return rest
    return ''


@require_http_methods(["GET"])
@api_login_required
def ai_status(request):
    """前端 @AI 按钮的显隐依据：没配 Key 或被管理员关掉就不亮出来。"""
    cfg = _get_ai_settings()
    return json_ok('', enabled=cfg['enabled'] and cfg['configured'])


@require_http_methods(["POST"])
@api_login_required
def ask_ai_assistant(request):
    """@AI 提问：用户消息正常落库，AI 以助理身份回答并标记 is_ai。"""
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

        question = _strip_ai_mention(content.strip())
        if not question:
            return json_fail('用 @AI 加上你的问题来召唤助理，例如：@AI 这道积分怎么解')

        user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        # 用户这条 @AI 消息原样存，搭子那边能看到他 @ 了助理
        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=partner_id,
            content=content
        )

        # 取最近 10 条会话当上下文，多了一是贵二是糊
        recent = (ChatMessage.objects.filter(
            sender_id=user_id, receiver_id=partner_id
        ) | ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id
        )).order_by('-created_at')[:10]
        chat_lines = []
        for msg in reversed(list(recent)):
            who = user.nickname if msg.sender_id == user_id else partner.nickname
            chat_lines.append(f'{who}: {msg.content}')
        chat_context = '\n'.join(chat_lines)

        ai_response, error = call_qianwen_api(question, chat_context)
        if error:
            return json_fail(error)

        # AI 回复落在同一条会话里（sender 记对方，两人都看得到），
        # is_read 直接标已读，不然对面聊天列表冒红点
        ChatMessage.objects.create(
            sender_id=partner_id,
            receiver_id=user_id,
            content=ai_response,
            is_read=True,
            is_ai=True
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
                'is_ai': msg.is_ai,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == user_id,
            })

        return json_ok('消息发送成功', messages=xiaoxi_list)
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def admin_get_ai_config(request):
    """管理端读取 AI 配置，Key 打码只给尾四位。"""
    cfg = _get_ai_settings()
    db_keys = set(SystemConfig.objects.filter(
        key__in=AI_CONFIG_KEYS).values_list('key', flat=True))
    api_key = cfg['api_key']
    masked = (api_key[:4] + '****' + api_key[-4:]) if len(api_key) > 8 else ('****' if api_key else '')
    return json_ok('', config={
        'api_key_masked': masked,
        'base_url': cfg['base_url'],
        'model': cfg['model'],
        'enabled': cfg['enabled'],
        'source': 'db' if 'ai_api_key' in db_keys else 'env',
    })


@require_http_methods(["POST"])
@api_admin_required
def admin_save_ai_config(request):
    """管理端保存 AI 配置到 SystemConfig，Key 留空表示不改动。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        field_map = {
            'api_key': 'ai_api_key',
            'base_url': 'ai_base_url',
            'model': 'ai_model',
        }
        saved = []
        for field, key in field_map.items():
            value = data.get(field)
            if value is None:
                continue
            value = str(value).strip()
            if field == 'api_key' and value == '':
                # 空 Key 视为不改，避免手滑把配好的 Key 清掉
                continue
            SystemConfig.objects.update_or_create(key=key, defaults={'value': value})
            saved.append(key)

        if 'enabled' in data:
            SystemConfig.objects.update_or_create(
                key='ai_enabled', defaults={'value': 'true' if data['enabled'] else 'false'})
            saved.append('ai_enabled')

        if not saved:
            return json_fail('没有要保存的配置项')

        return json_ok('AI配置已保存，聊天中的 @AI 助理立即生效')
    except Exception:
        return json_fail_safe('保存AI配置失败', exc=True)
