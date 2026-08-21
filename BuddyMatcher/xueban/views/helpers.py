"""公共助手：响应组装、请求体解析、用户信息序列化、安全错误处理。

统一收口所有 JSON 响应的构建逻辑，包括：
- json_ok / json_fail：标准成功/失败响应
- json_fail_safe：安全失败响应，对外返回友好提示，对内记录完整异常
- parse_json_body：统一 JSON 请求体解析
- serialize_user：用户模型序列化
"""

import json
import logging

from django.http import JsonResponse

logger = logging.getLogger('xueban')


def json_ok(message='操作成功', **payload):
    """成功响应。payload 里的键会成为响应顶层字段，比如 user、tasks。"""
    body = {'success': True, 'message': message}
    body.update(payload)
    return JsonResponse(body)


def json_fail(message, code=200):
    """失败响应。业务错误统一用 200 返回，前端按 success 字段判断。"""
    return JsonResponse({'success': False, 'message': message}, status=code)


def json_fail_safe(message, exc=None):
    """安全失败响应：对外返回友好提示，对内记录完整异常堆栈。

    替代 json_fail(f'...{str(e)}') 模式，避免内部异常信息泄露给前端。

    用法：
        except Exception:
            return json_fail_safe('登录失败，请稍后重试', exc=True)
    """
    if exc:
        logger.exception('API 安全拦截异常')
    return JsonResponse({'success': False, 'message': message}, status=200)


def parse_json_body(request):
    """解析 JSON 请求体，解析失败返回 None。

    之前有的接口直接把 request.body 丢给 json.loads，body 为空或者不是 JSON 时
    会抛异常，走一遍 except 再返回，既慢又绕。统一放这里处理。
    """
    try:
        return json.loads(request.body)
    except (ValueError, TypeError):
        return None


def parse_learning_tags(raw):
    """把 learning_tags 字段安全解析成列表。

    数据库里存的是 JSON 字符串，老数据可能是 None 或空字符串，
    这个函数统一兜底，永远返回一个列表。
    """
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        result = json.loads(raw)
        return result if isinstance(result, list) else []
    except (ValueError, TypeError):
        return []


def serialize_user(user):
    """把用户模型拍平成前端要的字典。

    字段比较多，登录、资料页、更新后回显三处都要用，抽出来避免三份重复代码。
    """
    return {
        'id': user.id,
        'nickname': user.nickname,
        'phone': user.phone,
        'role': user.role,
        'status': user.status,
        'avatar': user.avatar,
        'student_id': user.student_id,
        'real_name': user.real_name,
        'major': user.major,
        'college': user.college,
        'study_time_type': user.study_time_type,
        'study_pace': user.study_pace,
        'current_goal': user.current_goal,
        'daily_study_duration': user.daily_study_duration,
        'mbti': user.mbti,
        'future_plan': user.future_plan,
        'points': user.points,
        'partner_score': user.partner_score,
        'is_hidden': user.is_hidden,
        'friend_only': user.friend_only,
        'library_data_enabled': user.library_data_enabled,
        'bio': user.bio or '',
        'grade': user.grade or '',
        'learning_tags': parse_learning_tags(user.learning_tags),
        'notif_invite': user.notif_invite,
        'notif_message': user.notif_message,
        'notif_reply': user.notif_reply,
        'notif_study': user.notif_study,
        # 免打扰设置
        'dnd_enabled': user.dnd_enabled,
        'dnd_start_time': user.dnd_start_time or '22:00',
        'dnd_end_time': user.dnd_end_time or '08:00',
        'public_study_data': user.public_study_data,
        'allow_recommend': user.allow_recommend,
        'show_online_status': user.show_online_status,
        # 资料可见性
        'profile_visibility': user.profile_visibility,
    }
