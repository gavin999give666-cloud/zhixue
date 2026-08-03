"""礼物：给搭子送礼物，双方积分/搭子评分联动。

GIFT_PRICES 原来放在大 views.py 里，拆模块的时候跟着函数一起搬过来了，
前端判断礼物合法性全看这个表，加新礼物要记得两头一起改。
"""

import json

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import User, Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail


GIFT_PRICES = {
    'flower': 1,
    'thumbs_up': 3,
    'coffee': 10,
    'best_partner': 20
}


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def send_buddy_gift(request):
    yonghu_id = request.session['user_id']

    try:
        data = json.loads(request.body)
        dazi_id = data.get('partner_id')
        liwu_leixing = data.get('gift_type')

        if not dazi_id or not liwu_leixing:
            return json_fail('参数不完整')

        liwu_jia = GIFT_PRICES.get(liwu_leixing, 0)
        if liwu_jia == 0:
            return json_fail('无效的礼物类型')

        fasongzhe = User.objects.get(id=yonghu_id)
        jieshouzhe = User.objects.get(id=dazi_id)

        if fasongzhe.points < liwu_jia:
            return json_fail('积分不足')

        fasongzhe.points -= liwu_jia
        fasongzhe.save()

        # 收礼方拿 10% 积分和 5% 搭子评分，数字是先拍脑袋定的，后面看数据调
        duifang_huode = round(liwu_jia * 0.1, 1)
        jieshouzhe.points += duifang_huode
        jieshouzhe.partner_score += duifang_huode * 0.5
        jieshouzhe.save()

        gift_names = {
            'flower': '送你花花',
            'thumbs_up': '你真棒',
            'coffee': '喝杯茶吧',
            'best_partner': '最棒搭档'
        }
        liwu_mingcheng = gift_names.get(liwu_leixing, '礼物')

        # 赠送方也记一条通知，不然前端不知道刚才那笔积分去哪了
        Notification.objects.create(
            user_id=yonghu_id,
            category='gift',
            icon='🎁',
            title=f'成功赠送{liwu_mingcheng}',
            content=f'消耗积分-{liwu_jia}，对方获得积分+{duifang_huode}',
            related_id=jieshouzhe.id
        )

        # 接收方那边再补一条，这接口一次要写两条通知，漏一条就要被用户吐槽
        Notification.objects.create(
            user_id=dazi_id,
            category='gift',
            icon='🎁',
            title=f'收到{fasongzhe.nickname}赠送的{liwu_mingcheng}',
            content=f'获得积分+{duifang_huode}，搭子评分+{duifang_huode * 0.5}',
            related_id=fasongzhe.id
        )

        return json_ok(
            '礼物赠送成功',
            data={
                'cost': liwu_jia,
                'receiver_got': duifang_huode,
                'score_added': duifang_huode * 0.5,
                'sender_remaining_points': fasongzhe.points,
                'receiver_points': jieshouzhe.points,
                'receiver_score': jieshouzhe.partner_score
            }
        )
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except json.JSONDecodeError:
        return json_fail('请求数据格式错误')
    except Exception as e:
        return json_fail(f'赠送礼物失败: {str(e)}')
