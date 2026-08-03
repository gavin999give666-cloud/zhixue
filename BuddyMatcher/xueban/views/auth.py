"""认证相关接口：注册、登录、修改密码、退出。

从老的单文件 views.py 里拆出来的，函数名顺手从 api_* 改成了动词短语，
语义更直白一点。业务逻辑一个字没动，只是响应组装换成了 helpers。
"""

import hashlib

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import User
from ..library_score import calculate_single_user_score
from .decorators import api_login_required
from .helpers import json_ok, json_fail, parse_json_body, serialize_user


def hash_password(password):
    # 最早密码是明文存的，后来导出数据发现库里躺着一堆裸密码，连夜改成 sha256。
    # 没加盐是怕改动面太大把老数据搞失效，新项目千万别学。
    return hashlib.sha256(password.encode()).hexdigest()


@csrf_exempt
@require_http_methods(["POST"])
def authenticate_account(request):
    """登录：校验手机号 + 密码，成功后写 session。"""
    try:
        shuju = parse_json_body(request)
        shouji = shuju.get('phone', '')
        mima = shuju.get('password', '')

        if not shouji or not mima:
            return json_fail('请输入手机号和密码')

        # 这里用 get 而不是 filter，是赌手机号唯一，注册接口已经拦过重复了，
        # 查不到就按用户不存在处理，跟"密码错误"区分开。
        try:
            user = User.objects.get(phone=shouji)
        except User.DoesNotExist:
            return json_fail('用户不存在')

        if user.password != hash_password(mima):
            return json_fail('密码错误')

        request.session['user_id'] = user.id
        request.session['user_nickname'] = user.nickname

        return json_ok('登录成功', user=serialize_user(user))

    except Exception as e:
        return json_fail('登录失败: ' + str(e))


@csrf_exempt
@require_http_methods(["POST"])
def create_learner_account(request):
    """注册：创建账号，顺手用学号算一次图书馆搭子评分。"""
    try:
        data = parse_json_body(request)

        nickname = data.get('nickname', '')
        phone = data.get('phone', '')
        password = data.get('password', '')
        email = data.get('email', '')

        student_id = data.get('studentId', '')
        real_name = data.get('realName', '')
        major = data.get('majorText', '')
        college = data.get('collegeText', '')

        study_time_type = data.get('studyTimeType', '')
        study_pace = data.get('studyPace', '')
        current_goal = data.get('currentGoal', '')
        daily_study_duration = data.get('dailyStudyDuration', '')
        mbti = data.get('mbti', '')
        future_plan = data.get('futurePlan', '')

        if not nickname or not phone or not password:
            return json_fail('请填写完整的账号信息')

        if User.objects.filter(phone=phone).exists():
            return json_fail('该手机号已被注册')

        # 注册时就算一次搭子评分，是产品当时拍的：首页推荐要"零等待"，
        # 结果把计算压到注册接口里了。学号算不出来就默认 0.0，别让注册流程挂掉。
        partner_score = 0.0
        if student_id:
            try:
                partner_score = calculate_single_user_score(int(student_id))
            except:
                partner_score = 0.0

        user = User.objects.create(
            nickname=nickname,
            email=email,
            password=hash_password(password),
            phone=phone,
            student_id=student_id,
            real_name=real_name,
            major=major,
            college=college,
            study_time_type=study_time_type,
            study_pace=study_pace,
            current_goal=current_goal,
            daily_study_duration=daily_study_duration,
            mbti=mbti,
            future_plan=future_plan,
            status='学习中',
            partner_score=partner_score
        )

        return json_ok('注册成功', user=serialize_user(user))

    except Exception as e:
        return json_fail('注册失败: ' + str(e))


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def reset_account_password(request):
    """修改密码：校验旧密码、两次新密码一致，再落库。"""
    try:
        user = User.objects.get(id=request.session.get('user_id'))
        data = parse_json_body(request)

        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')

        if not old_password or not new_password or not confirm_password:
            return json_fail('请填写完整信息')

        if user.password != hash_password(old_password):
            return json_fail('原密码错误')

        if new_password != confirm_password:
            return json_fail('两次输入的密码不一致')

        if len(new_password) < 6:
            return json_fail('新密码长度不能少于6位')

        user.password = hash_password(new_password)
        user.save()

        # 改密码这种敏感操作按理该再验一次身份，当时排期太紧砍了，先记账上。
        return json_ok('密码修改成功')

    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception as e:
        return json_fail('修改密码失败: ' + str(e))


@csrf_exempt
@require_http_methods(["POST"])
def destroy_session(request):
    """退出登录：直接把 session 清空。"""
    try:
        # flush 会把整张 session 记录删掉，比手动 delete 干净，
        # 防止别人拿旧 session id 继续冒充登录态。
        request.session.flush()
        return json_ok('退出成功')
    except Exception as e:
        return json_fail('退出失败: ' + str(e))
