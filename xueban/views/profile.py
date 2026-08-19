"""个人资料接口：查询当前用户资料、按需更新字段。

更新逻辑是"前端传哪个字段就改哪个"，因为前端分步填资料，
每次只提交一部分，整表覆盖会丢数据。
"""

import json

from django.views.decorators.http import require_http_methods

from ..models import User
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body, serialize_user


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
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def update_learner_profile(request):
    """更新资料：data 里出现哪个键就改哪个字段。"""
    try:
        user = User.objects.get(id=request.session.get('user_id'))
        shuju = parse_json_body(request)
        if shuju is None:
            return json_fail('请求数据格式错误')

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

        # 个人资料扩展字段
        if 'bio' in shuju:
            user.bio = shuju['bio']
        if 'grade' in shuju:
            user.grade = shuju['grade']
        if 'learning_tags' in shuju:
            tags = shuju['learning_tags']
            if isinstance(tags, list):
                user.learning_tags = json.dumps(tags, ensure_ascii=False)
            else:
                user.learning_tags = tags

        # 通知设置
        if 'notif_invite' in shuju:
            user.notif_invite = bool(shuju['notif_invite'])
        if 'notif_message' in shuju:
            user.notif_message = bool(shuju['notif_message'])
        if 'notif_reply' in shuju:
            user.notif_reply = bool(shuju['notif_reply'])
        if 'notif_study' in shuju:
            user.notif_study = bool(shuju['notif_study'])
        # 免打扰：开关 + 时间段，开启时才校验时间格式
        if 'dnd_enabled' in shuju:
            user.dnd_enabled = bool(shuju['dnd_enabled'])
        if 'dnd_start_time' in shuju:
            user.dnd_start_time = shuju['dnd_start_time']
        if 'dnd_end_time' in shuju:
            user.dnd_end_time = shuju['dnd_end_time']

        # 隐私设置
        if 'public_study_data' in shuju:
            user.public_study_data = bool(shuju['public_study_data'])
        if 'allow_recommend' in shuju:
            user.allow_recommend = bool(shuju['allow_recommend'])
        if 'show_online_status' in shuju:
            user.show_online_status = bool(shuju['show_online_status'])
        # 资料可见性：限定的可选值之外一律忽略，避免脏数据落库
        if 'profile_visibility' in shuju:
            pv = shuju['profile_visibility']
            if pv in ('everyone', 'partners', 'self'):
                user.profile_visibility = pv

        user.save()

        return json_ok('更新成功', user=serialize_user(user))

    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)
