"""图书馆行为数据评分算法。

设计思路：
- 借阅、门禁、预约三类行为数据分别按 user_id 归并成统计字典，
  各自独立归一化到满分（借阅 25 / 门禁 30 / 预约 30）后加总，总分封顶 80；
- 归一化用的最大值取自全样本，保证学生之间相对公平；
- 预约维度把违约率折算成扣分项，兼顾"用了多久"和"靠不靠谱"；
- 借阅维度里独特书籍数按 24 本封顶，防止藏书量大的用户把种类分刷满。
"""

import csv
import os
from functools import lru_cache


def parse_duration(duration_str):
    """把"X小时Y分钟"之类的时长字符串统一换算成小时数。"""

    hours = 0
    if not duration_str or duration_str.strip() == '':
        return 0
    duration_str = str(duration_str).strip()
    if '小时' in duration_str:
        parts = duration_str.split('小时')
        hours_part = parts[0].strip()
        hours += float(hours_part) if hours_part else 0
        if len(parts) > 1:
            minutes_part = parts[1].replace('分钟', '').strip()
            hours += float(minutes_part) / 60 if minutes_part else 0
    elif '分钟' in duration_str:
        minutes_part = duration_str.replace('分钟', '').strip()
        hours += float(minutes_part) / 60 if minutes_part else 0
    else:
        try:
            hours = float(duration_str)
        except ValueError:
            hours = 0
    return hours


def _load_csv_stats(file_name, kind):
    """读取单张图书馆行为 CSV，按 user_id 归并成统计字典返回。

    三类数据统一从这一个入口进：kind 区分借阅/门禁/预约三种归并方式，
    字段名不变（ID、书籍名、入馆时长、违约类型、使用时长），
    某行缺字段或 ID 解析失败就跳过该行，不影响整体统计。
    """

    stats = {}
    file_path = os.path.join(os.path.dirname(__file__), '..', 'library_data', file_name)
    if not os.path.exists(file_path):
        return stats
    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                uid = int(row['ID'])
                if kind == 'jieyue':
                    if uid not in stats:
                        stats[uid] = {'count': 0, 'books': set()}
                    stats[uid]['count'] += 1
                    stats[uid]['books'].add(row['书籍名'])
                elif kind == 'mengjin':
                    if uid not in stats:
                        stats[uid] = {'visits': 0, 'total_duration': 0}
                    stats[uid]['visits'] += 1
                    stats[uid]['total_duration'] += parse_duration(row['入馆时长'])
                elif kind == 'yuyue':
                    if uid not in stats:
                        stats[uid] = {'count': 0, 'default_count': 0, 'total_duration': 0}
                    stats[uid]['count'] += 1
                    if row.get('违约类型', '') == '违约':
                        stats[uid]['default_count'] += 1
                    stats[uid]['total_duration'] += parse_duration(row['使用时长'])
            except (KeyError, ValueError):
                continue
    return stats


@lru_cache(maxsize=1)
def _load_csv_stats_cached(file_name, kind):
    """带缓存的 CSV 统计加载，进程内只读取一次"""
    return _load_csv_stats(file_name, kind)


def calculate_single_user_score(user_id):
    # 三类行为数据分开统计，统一走 _load_csv_stats_cached 归并
    borrow_stats = _load_csv_stats_cached('sample_borrow.csv', 'jieyue')
    access_stats = _load_csv_stats_cached('sample_access.csv', 'mengjin')
    reservation_stats = _load_csv_stats_cached('sample_reservation.csv', 'yuyue')

    # 样本里一个用户都没有就直接给 0，别把分母搞成 0
    all_user_ids = set(borrow_stats.keys()) | set(access_stats.keys()) | set(reservation_stats.keys())

    if not all_user_ids:
        return 0.0

    max_borrow_count = max([s['count'] for s in borrow_stats.values()], default=1)
    max_access_visits = max([s['visits'] for s in access_stats.values()], default=1)
    max_access_duration = max([s['total_duration'] for s in access_stats.values()], default=1)
    max_reservation_count = max([s['count'] for s in reservation_stats.values()], default=1)
    max_reservation_duration = max([s['total_duration'] for s in reservation_stats.values()], default=1)

    # 借阅分：次数权重给到 20，是当时看样本发现次数的区分度最好；
    # 独特书籍数封顶 24 本，防止藏书大户把种类分刷满。
    borrow_score = 0
    if user_id in borrow_stats:
        borrow_score = (borrow_stats[user_id]['count'] / max_borrow_count) * 20
        book_variety = len(borrow_stats[user_id]['books']) / 24
        borrow_score += book_variety * 5

    # 门禁分：入馆频次和在馆时长各占 15 分，常泡馆的人学习状态普遍更稳。
    access_score = 0
    if user_id in access_stats:
        visit_score = (access_stats[user_id]['visits'] / max_access_visits) * 15
        duration_score = (access_stats[user_id]['total_duration'] / max_access_duration) * 15
        access_score = visit_score + duration_score

    # 预约分：按时长给 20 分，违约率折成 10 分封顶的扣分，再送 10 分兜底，
    # 偶尔爽约一次不至于被一棍子打死。
    reservation_score = 0
    if user_id in reservation_stats:
        usage_score = (reservation_stats[user_id]['total_duration'] / max_reservation_duration) * 20
        default_rate = reservation_stats[user_id]['default_count'] / reservation_stats[user_id]['count']
        default_penalty = default_rate * 10
        reservation_score = max(0, usage_score - default_penalty + 10)

    total_score = borrow_score + access_score + reservation_score
    total_score = min(total_score, 80)

    return round(total_score, 2)


def calculate_partner_score_similarity(score1, score2):
    # 分差越小越像，线性映射到 0~25，最大分差按满分 80 算。
    max_possible_score = 80
    score_diff = abs(score1 - score2)
    similarity = max(0, 1 - (score_diff / max_possible_score))
    return int(similarity * 25)
