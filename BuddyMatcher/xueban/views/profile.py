"""个人资料接口：查询当前用户资料、按需更新字段。

更新逻辑是"前端传哪个字段就改哪个"，因为前端分步填资料，
每次只提交一部分，整表覆盖会丢数据。
"""

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import User
from .decorators import api_login_required
from .helpers import json_ok, json_fail, parse_json_body, serialize_user


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_learner_profile(request):
    """获取当前登录用户的完整资料。"""
    try:
        # 登录装饰器只保证 session 里有 user_id，不代表用户还在库里，
        # 所以这里还得真查一次，用户被删了就直接报不存在。
        yonghu_id = request.session.get('user_id')
        user = User.objects.get(id=yonghu_id)
        return json_ok('获取成功', user=serialize_user(user))
    except User.DoesNotExist:
        return json_fail('用户不存在')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def update_learner_profile(request):
    """更新资料：data 里出现哪个键就改哪个字段。"""
    try:
        user = User.objects.get(id=request.session.get('user_id'))
        shuju = parse_json_body(request)

        if 'nickname' in shuju:
            user.nickname = shuju['nickname']
        if 'status' in shuju:
            user.status = shuju['status']
        if 'avatar' in shuju:
            user.avatar = shuju['avatar']
        if 'phone' in shuju:
            user.phone = shuju['phone']
        if 'major' in shuju:
            user.major = shuju['major']
        if 'college' in shuju:
            user.college = shuju['college']
        if 'email' in shuju:
            user.email = shuju['email']
        if 'student_id' in shuju:
            user.student_id = shuju['student_id']
        if 'real_name' in shuju:
            user.real_name = shuju['real_name']
        if 'study_time_type' in shuju:
            user.study_time_type = shuju['study_time_type']
        if 'study_pace' in shuju:
            user.study_pace = shuju['study_pace']
        if 'current_goal' in shuju:
            user.current_goal = shuju['current_goal']
        if 'daily_study_duration' in shuju:
            user.daily_study_duration = shuju['daily_study_duration']
        if 'mbti' in shuju:
            user.mbti = shuju['mbti']
        if 'future_plan' in shuju:
            user.future_plan = shuju['future_plan']
        if 'is_hidden' in shuju:
            user.is_hidden = shuju['is_hidden']
        if 'friend_only' in shuju:
            user.friend_only = shuju['friend_only']
        if 'library_data_enabled' in shuju:
            library_data_changed = user.library_data_enabled != shuju['library_data_enabled']
            user.library_data_enabled = shuju['library_data_enabled']

            # 关闭高安全社交计划要扣 80 分搭子评分，运营定的规则。
            # 这里扣完立即保存返回，防止走到后面又被普通 save 覆盖掉。
            if library_data_changed and not user.library_data_enabled:
                user.partner_score = max(0, user.partner_score - 80)
                user.save()
                return json_ok('已关闭高安全社交计划，搭子评分已调整', user=serialize_user(user))

        user.save()

        return json_ok('更新成功', user=serialize_user(user))

    except User.DoesNotExist:
        return json_fail('用户不存在')
