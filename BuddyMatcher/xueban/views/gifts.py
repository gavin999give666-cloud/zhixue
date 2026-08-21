"""礼物：给搭子送礼物，双方积分/搭子评分联动。

GIFT_PRICES 原来放在大 views.py 里，拆模块的时候跟着函数一起搬过来了，
前端判断礼物合法性全看这个表，加新礼物要记得两头一起改。
"""

from django.db import transaction
from django.views.decorators.http import require_http_methods

from ..models import User, Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


GIFT_PRICES = {
    'flower': 1,
    'thumbs_up': 3,
    'coffee': 10,
    'best_partner': 20
}


@require_http_methods(["POST"])
@api_login_required
@transaction.atomic
def send_buddy_gift(request):
    user_id = request.session['user_id']

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        partner_id = data.get('partner_id')
        gift_type = data.get('gift_type')

        if not partner_id or not gift_type:
            return json_fail('参数不完整')

        gift_price = GIFT_PRICES.get(gift_type, 0)
        if gift_price == 0:
            return json_fail('无效的礼物类型')

        sender = User.objects.select_for_update().get(id=user_id)
        receiver = User.objects.select_for_update().get(id=partner_id)

        if sender.points < gift_price:
            return json_fail('积分不足')

        # 礼物是两个人的互动，光收礼方有进账没人愿意送：
        # 送方扣积分但补 10% 搭子评分，收方拿 30% 积分 + 15% 搭子评分
        sender.points -= gift_price
        sender.partner_score += round(gift_price * 0.1, 1)
        sender.save()

        receiver_gain = round(gift_price * 0.3, 1)
        receiver_score_gain = round(gift_price * 0.15, 1)
        sender_score_gain = round(gift_price * 0.1, 1)
        receiver.points += receiver_gain
        receiver.partner_score += receiver_score_gain
        receiver.save()

        gift_names = {
            'flower': '送你花花',
            'thumbs_up': '你真棒',
            'coffee': '喝杯茶吧',
            'best_partner': '最棒搭档'
        }
        gift_name = gift_names.get(gift_type, '礼物')

        # 赠送方也记一条通知，不然前端不知道刚才那笔积分去哪了
        Notification.objects.create(
            user_id=user_id,
            category='gift',
            icon='🎁',
            title=f'成功赠送{gift_name}',
            content=f'消耗积分-{gift_price}，搭子评分+{sender_score_gain}，对方获得积分+{receiver_gain}',
            related_id=receiver.id
        )

        # 接收方那边再补一条，这接口一次要写两条通知，漏一条就要被用户吐槽
        Notification.objects.create(
            user_id=partner_id,
            category='gift',
            icon='🎁',
            title=f'收到{sender.nickname}赠送的{gift_name}',
            content=f'获得积分+{receiver_gain}，搭子评分+{receiver_score_gain}',
            related_id=sender.id
        )

        return json_ok(
            '礼物赠送成功',
            data={
                'cost': gift_price,
                'receiver_got': receiver_gain,
                'score_added': receiver_score_gain,
                'sender_score_added': sender_score_gain,
                'sender_remaining_points': sender.points,
                'receiver_points': receiver.points,
                'receiver_score': receiver.partner_score
            }
        )
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('赠送礼物失败，请稍后重试', exc=True)
