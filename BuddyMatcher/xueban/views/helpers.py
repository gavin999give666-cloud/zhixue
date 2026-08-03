"""公共助手：响应组装、请求体解析、用户信息序列化。

历史遗留：早期接口都是手写 JsonResponse，字段拼起来又长又容易漏，后来统一收口到这里。
"""

import json

from django.http import JsonResponse


def json_ok(message='操作成功', **payload):
    """成功响应。payload 里的键会成为响应顶层字段，比如 user、tasks。

    >>> json_ok('登录成功', user={'id': 1}).content
    b'{"success": true, "message": "\\xe7\\x99\\xbb\\xe5\\xbd\\x95\\xe6\\x88\\x90\\xe5\\x8a\\x9f", "user": {"id": 1}}'
    """
    body = {'success': True, 'message': message}
    body.update(payload)
    return JsonResponse(body)


def json_fail(message, code=200):
    """失败响应。业务错误统一用 200 返回，前端按 success 字段判断，HTTP 状态码留给真正的异常。

    TODO: 以后如果做监控，可以在这里补一个错误码映射，前端就不用手写字符串判断了。
    """
    return JsonResponse({'success': False, 'message': message}, status=code)


def parse_json_body(request):
    """解析 JSON 请求体，解析失败返回 None。

    之前有的接口直接把 request.body 丢给 json.loads，body 为空或者不是 JSON 时
    会抛异常，走一遍 except 再返回，既慢又绕。统一放这里处理。
    """
    try:
        return json.loads(request.body)
    except (ValueError, TypeError):
        return None


def serialize_user(user):
    """把用户模型拍平成前端要的字典。

    字段比较多，登录、资料页、更新后回显三处都要用，抽出来避免三份重复代码。
    """
    return {
        'id': user.id,
        'nickname': user.nickname,
        'phone': user.phone,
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
    }
