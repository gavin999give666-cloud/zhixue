"""认证相关接口：注册、登录、修改密码、退出。

从老的单文件 views.py 里拆出来的，函数名顺手从 api_* 改成了动词短语，
语义更直白一点。业务逻辑一个字没动，只是响应组装换成了 helpers。
"""

from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

import random
import time

from ..models import User
from ..library_score import calculate_single_user_score
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body, serialize_user


def hash_password(password):
    # 最早密码是明文存的，后来导出数据发现库里躺着一堆裸密码，连夜改的哈希。
    # 中间用过一阵 sha256（没加盐，老数据还在兼容迁移中），现在统一换成
    # Django 自带的 PBKDF2，加盐、迭代次数都交给框架，别自己造轮子。
    return make_password(password)


def verify_password(raw_password, hashed_password):
    """校验密码，兼容旧版 SHA-256 格式"""
    # 旧格式：64位十六进制字符串（SHA-256）
    if len(hashed_password) == 64 and all(c in '0123456789abcdef' for c in hashed_password):
        # 旧格式：用 SHA-256 校验，校验通过后需要标记迁移
        import hashlib
        if hashlib.sha256(raw_password.encode()).hexdigest() == hashed_password:
            return True  # 调用方应在登录成功后重新哈希
        return False
    # 新格式：PBKDF2
    return check_password(raw_password, hashed_password)


@ratelimit(key='ip', rate='5/m', block=True)
@require_http_methods(["POST"])
def authenticate_account(request):
    """登录：校验手机号 + 密码，成功后写 session。"""
    try:
        request_data = parse_json_body(request)
        if request_data is None:
            return json_fail('请求体格式错误')
        phone = request_data.get('phone', '')
        password = request_data.get('password', '')

        if not phone or not password:
            return json_fail('请输入手机号和密码')

        # 这里用 get 而不是 filter，是赌手机号唯一，注册接口已经拦过重复了，
        # 查不到就按用户不存在处理，跟"密码错误"区分开。
        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            return json_fail('用户不存在')

        # 被封禁的账号直接拦在门口，不给验密码的机会
        if user.is_disabled:
            return json_fail('该账号已被封禁，如有疑问请联系平台管理员')

        if not verify_password(password, user.password):
            return json_fail('密码错误')

        # 登录成功后检测旧格式密码，自动升级
        if len(user.password) == 64 and all(c in '0123456789abcdef' for c in user.password):
            user.password = hash_password(password)  # 重新用 PBKDF2 哈希
            user.save()

        request.session['user_id'] = user.id
        request.session['user_nickname'] = user.nickname

        return json_ok('登录成功', user=serialize_user(user))

    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@ratelimit(key='ip', rate='3/h', block=True)
@require_http_methods(["POST"])
def create_learner_account(request):
    """注册：创建账号，顺手用学号算一次图书馆搭子评分。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求体格式错误')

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
            except Exception:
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

    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def reset_account_password(request):
    """修改密码：校验旧密码、两次新密码一致，再落库。"""
    try:
        user = User.objects.get(id=request.session.get('user_id'))
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求体格式错误')

        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')

        if not old_password or not new_password or not confirm_password:
            return json_fail('请填写完整信息')

        if not verify_password(old_password, user.password):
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
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
def destroy_session(request):
    """退出登录：直接把 session 清空。"""
    try:
        # flush 会把整张 session 记录删掉，比手动 delete 干净，
        # 防止别人拿旧 session id 继续冒充登录态。
        request.session.flush()
        return json_ok('退出成功')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@ratelimit(key='ip', rate='5/h', block=True)
@require_http_methods(["POST"])
def send_reset_code(request):
    """找回密码第一步：校验手机号，生成 6 位验证码存进 session。

    真实产品这里该接短信网关，演示环境没有短信通道，验证码直接随
    响应回传给前端展示（页面上标注了"演示环境"），代码本身按
    "发送-校验-过期"的完整链路实现，接上网关就能用。
    """
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求体格式错误')

        phone = (data.get('phone') or '').strip()
        if len(phone) != 11 or not phone.isdigit():
            return json_fail('请输入正确的11位手机号')

        if not User.objects.filter(phone=phone).exists():
            # 找回密码的流程里用户得知道自己手机号没注册，这里直说比绕弯子体验好
            return json_fail('该手机号尚未注册')

        code = f'{random.randint(0, 999999):06d}'
        # 验证码 10 分钟有效，存 session 而不是建表：一张验证码不值得单独建模型
        request.session['pwd_reset'] = {
            'phone': phone,
            'code': code,
            'expire_at': time.time() + 600,
        }

        return json_ok('验证码已发送（演示环境直接显示，10分钟内有效）', demo_code=code)
    except Exception:
        return json_fail_safe('验证码发送失败，请稍后重试', exc=True)


@ratelimit(key='ip', rate='5/h', block=True)
@require_http_methods(["POST"])
def reset_forgotten_password(request):
    """找回密码第二步：校验验证码 + 新密码，通过后改写密码。

    校验顺序刻意先验码再验密码强度：码错了连密码格式都不用看，
    少暴露一点信息。重置成功后清掉 session 里的验证码记录，
    防止拿同一个码反复重置。
    """
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求体格式错误')

        phone = (data.get('phone') or '').strip()
        code = (data.get('code') or '').strip()
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')

        reset_info = request.session.get('pwd_reset')
        if not reset_info:
            return json_fail('请先获取验证码')

        if time.time() > reset_info['expire_at']:
            request.session.pop('pwd_reset', None)
            return json_fail('验证码已过期，请重新获取')

        if reset_info['phone'] != phone:
            return json_fail('手机号与获取验证码的号码不一致')

        if code != reset_info['code']:
            return json_fail('验证码错误')

        if not new_password or not confirm_password:
            return json_fail('请填写完整信息')

        if new_password != confirm_password:
            return json_fail('两次输入的密码不一致')

        if len(new_password) < 6:
            return json_fail('新密码长度不能少于6位')

        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            return json_fail('用户不存在')

        user.password = hash_password(new_password)
        user.save(update_fields=['password'])

        # 用完即弃，同一个验证码只能重置一次
        request.session.pop('pwd_reset', None)
        return json_ok('密码重置成功，请使用新密码登录')
    except Exception:
        return json_fail_safe('密码重置失败，请稍后重试', exc=True)
