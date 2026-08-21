"""图书馆行为分算法（五维加权模型）。

算法源自图书馆 TOP100 读者评选口径，五大维度各占 20%。
本平台口径与原评选不同：统计用户自建档以来的全量记录而非单学期，
子分按系数线性累积、不设 100 封顶，因此重度用户总分可以突破 100；
规则内的附加扣分/加分上限（变异系数扣 20、长时使用加 30、负面行为扣 30）
是算法原文条款，予以保留。

维度内部规则：
- 入馆时间：每 0.1h 计 0.0068 分；全站到馆最旺的连续 3 个月里，
  月到馆次数变异系数超 0.10 后每增 0.01 扣 0.5，最多扣 20（惩罚三天打鱼两天晒网）；
- 入馆次数：每次真入馆 +0.218 分，UseTime 为空的假入馆一律剔除；
- 预约时间：每 5min 计 0.0068 分；单次 6-8h/8-10h/10h 以上
  分别 +0.24/+0.28/+0.30，加分上限 30；
- 预约次数：每次真实使用 +0.74 分；违约按惩罚函数逐次扣
  penalty = 5*(1-0.5*p^1.2)*(1+1.5*v^0.7)，单次截断在 [2.5, 5]，
  出席率不足 90% 每低 3 个百分点扣 2.5，两项合计最多扣 30
  （p 是该用户入馆次数的全站分位，v 是违约率，让高频守规用户不被误伤）；
- 借阅行为：每册 +3.0 分。

数据源为 library_data/ 下的三张真实数据表（出入馆、座位预约、借阅），
统计全量记录后按用户归并，进程内缓存一次。
"""

import csv
import math
import os
import re
from bisect import bisect_left
from functools import lru_cache

DATA_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'library_data'))

_DATE_RE = re.compile(r'^\s*(\d{1,2})/(\d{1,2})/(\d{4})')

# 五个维度的统一权重
_DIM_WEIGHT = 0.2


def _parse_float(value):
    """UseTime（小时）和使用时长（分钟）列都是纯数字或空串，统一安全解析。"""
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return 0.0


def _month_index(visit_time):
    """出入馆日期是 日/月/年 格式，折算成全局月份序号用于找连续 3 个月窗口。"""
    m = _DATE_RE.match(visit_time or '')
    if not m:
        return None
    month = int(m.group(2))
    if not 1 <= month <= 12:
        return None
    return int(m.group(3)) * 12 + (month - 1)


def _empty_user():
    return {
        'visit_hours': 0.0, 'visit_count': 0, 'visit_months': {},
        'borrow_count': 0,
        'res_total': 0, 'res_default': 0, 'res_attend': 0, 'res_cancel': 0,
        'res_minutes': 0.0, 'res_long_bonus': 0.0,
    }


@lru_cache(maxsize=4)
def _build_library_stats(data_dir):
    """扫描三张真实 CSV，归并出算分所需的用户级统计量和全站口径。

    返回 (users, window_months, sorted_visits)：
    - users: 学号 -> 统计字典；
    - window_months: 全站到馆频次最高的连续 3 个月序号（变异系数扣分窗口）；
    - sorted_visits: 全站用户真入馆次数的升序列表（算分位用）。
    """
    users = {}
    global_months = {}

    visit_path = os.path.join(data_dir, 'visit_real.csv')
    if os.path.exists(visit_path):
        with open(visit_path, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                uid = (row.get('CardId') or '').strip()
                if not uid:
                    continue
                hours = _parse_float(row.get('UseTime'))
                if hours <= 0:
                    continue  # 假入馆：没有出馆时长的记录直接剔除
                u = users.setdefault(uid, _empty_user())
                u['visit_hours'] += hours
                u['visit_count'] += 1
                mi = _month_index(row.get('VisitTime'))
                if mi is not None:
                    u['visit_months'][mi] = u['visit_months'].get(mi, 0) + 1
                    global_months[mi] = global_months.get(mi, 0) + 1

    borrow_path = os.path.join(data_dir, 'borrow_real.csv')
    if os.path.exists(borrow_path):
        with open(borrow_path, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                uid = (row.get('reader_id') or '').strip()
                if not uid:
                    continue
                users.setdefault(uid, _empty_user())['borrow_count'] += 1

    res_path = os.path.join(data_dir, 'reservation_real.csv')
    if os.path.exists(res_path):
        with open(res_path, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                uid = (row.get('学号') or '').strip()
                if not uid:
                    continue
                u = users.setdefault(uid, _empty_user())
                u['res_total'] += 1
                if (row.get('违约类型') or '').strip() != '未违约':
                    u['res_default'] += 1
                status = (row.get('使用状态') or '').strip()
                if status == '已使用':
                    u['res_attend'] += 1
                elif status == '用户取消':
                    u['res_cancel'] += 1
                minutes = _parse_float(row.get('使用时长'))
                if minutes > 0:
                    u['res_minutes'] += minutes
                    if minutes >= 600:
                        u['res_long_bonus'] += 0.30
                    elif minutes >= 480:
                        u['res_long_bonus'] += 0.28
                    elif minutes >= 360:
                        u['res_long_bonus'] += 0.24

    window_months = _find_peak_window(global_months)
    sorted_visits = sorted(u['visit_count'] for u in users.values())
    return users, window_months, sorted_visits


def _find_peak_window(global_months):
    """找全站到馆频次最高的连续 3 个日历月，找不到 3 个月数据就返回 None。"""
    if not global_months:
        return None
    lo, hi = min(global_months), max(global_months)
    if hi - lo < 2:
        return None
    best_window, best_total = None, -1
    for mi in range(lo, hi - 1):
        total = sum(global_months.get(mi + k, 0) for k in range(3))
        if total > best_total:
            best_total = total
            best_window = (mi, mi + 1, mi + 2)
    return best_window


def _visit_stability_penalty(u, window_months):
    """变异系数扣分：主要 3 个月的月到馆次数波动越大扣得越多，上限 20。"""
    if not window_months:
        return 0.0
    counts = [u['visit_months'].get(mi, 0) for mi in window_months]
    mean = sum(counts) / 3.0
    if mean <= 0:
        return 0.0
    std = math.sqrt(sum((c - mean) ** 2 for c in counts) / 3.0)
    cv = std / mean
    if cv <= 0.10:
        return 0.0
    steps = math.ceil((cv - 0.10) / 0.01 - 1e-9)
    return min(20.0, steps * 0.5)


def _reservation_negative_penalty(u, sorted_visits):
    """违约惩罚 + 出席率惩罚，合计封顶 30。"""
    no_show = u['res_default']
    attend_base = u['res_attend'] + u['res_cancel']
    attend_rate = u['res_attend'] / attend_base if attend_base > 0 else 1.0

    penalty = 0.0
    if no_show > 0 and sorted_visits:
        p = bisect_left(sorted_visits, u['visit_count']) / len(sorted_visits)
        v = no_show / max(1, u['res_total'])
        per = 5 * (1 - 0.5 * p ** 1.2) * (1 + 1.5 * v ** 0.7)
        per = min(5.0, max(2.5, per))
        penalty += per * no_show
    if attend_rate < 0.9:
        penalty += math.ceil((0.9 - attend_rate) / 0.03 - 1e-9) * 2.5
    return min(30.0, penalty)


def calculate_score_detail(user_id, data_dir=None):
    """算单个用户的五维行为分明细，返回各维度子分与总分。"""
    data_dir = os.path.normpath(data_dir) if data_dir else DATA_DIR
    users, window_months, sorted_visits = _build_library_stats(data_dir)
    u = users.get(str(user_id).strip())
    if u is None:
        return {'visit_hours': 0.0, 'visit_count': 0.0, 'reserve_time': 0.0,
                'reserve_count': 0.0, 'borrow': 0.0, 'total': 0.0}

    # 入馆时间：0.1h 计 0.0068 分等价于每小时 0.068 分，不封顶
    visit_hours = max(0.0, u['visit_hours'] * 0.068
                      - _visit_stability_penalty(u, window_months))
    visit_count = u['visit_count'] * 0.218
    # 预约时间：5min 计 0.0068 分等价于每分钟 0.00136 分，长时使用另加分
    reserve_time = u['res_minutes'] * 0.00136 + min(30.0, u['res_long_bonus'])
    reserve_count = max(0.0, u['res_attend'] * 0.74
                        - _reservation_negative_penalty(u, sorted_visits))
    borrow = u['borrow_count'] * 3.0

    total = _DIM_WEIGHT * (visit_hours + visit_count + reserve_time
                           + reserve_count + borrow)
    return {
        'visit_hours': visit_hours, 'visit_count': visit_count,
        'reserve_time': reserve_time, 'reserve_count': reserve_count,
        'borrow': borrow, 'total': round(total, 2),
    }


def calculate_single_user_score(user_id, data_dir=None):
    """单个用户的图书馆行为分（0 起步、不封顶），无任何记录时返回 0。"""
    return calculate_score_detail(user_id, data_dir)['total']


def calculate_partner_score_similarity(score1, score2):
    # 分差越小越像。行为分不封顶，分母取两人中较高分自归一化，映射到 0~25。
    denom = max(score1, score2, 1.0)
    similarity = max(0, 1 - abs(score1 - score2) / denom)
    return int(similarity * 25)
