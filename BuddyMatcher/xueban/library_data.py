"""真实图书馆行为数据解析与用户多维画像构建。

数据源（library_data/ 目录下的真实脱敏数据）：
    borrow_real.csv        借阅记录：reader_id / basic_title / borrow_time
    visit_real.csv         门禁进出记录：CardId / VisitTime / UseTime
    reservation_real.csv   座位预约记录：学号 / 空间区域 / 使用时长 / 违约类型

设计思路：
- 三类行为数据按用户ID（学号/卡号）归并成画像字典，进程内只解析一次并缓存；
- 每类画像提取多维特征：书籍偏好集合、入馆时段分布（24维向量）、空间偏好集合、
  行为可靠性（签到率/违约率），供相似度引擎计算用户间真实匹配度；
- 解析容错：缺字段、非法ID、非法时长一律跳过该行，单行异常不影响整体。
"""

import csv
import os
from collections import defaultdict
from functools import lru_cache

# 真实数据所在目录（相对本文件）
_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'library_data')


# ============================================================
# 基础解析工具
# ============================================================

def _clean_id(raw):
    """清洗用户ID：去空白、去零宽字符；空串或纯符号返回 None。"""
    if raw is None:
        return None
    s = str(raw).replace('\ufeff', '').strip().replace(' ', '')
    if not s or not s.isdigit():
        return None
    return s


def _parse_hour_float(raw):
    """解析门禁 UseTime：'.8'、'2.3'、'2小时30分' 等 → 小时数。"""
    if raw is None:
        return 0.0
    s = str(raw).strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        pass
    # 兼容 "X小时Y分钟" 格式
    hours = 0.0
    if '小时' in s:
        parts = s.split('小时')
        try:
            hours += float(parts[0].strip())
        except ValueError:
            pass
        if len(parts) > 1:
            minute_part = parts[1].replace('分钟', '').strip()
            try:
                hours += float(minute_part) / 60
            except ValueError:
                pass
    elif '分钟' in s:
        minute_part = s.replace('分钟', '').strip()
        try:
            hours += float(minute_part) / 60
        except ValueError:
            pass
    return round(hours, 2)


def _parse_datetime_hour(raw):
    """解析 '11/2/2026 16:08:57' 或 '2026-01-01 09:24:55' → 小时(0-23)。
    解析失败返回 None。"""
    if not raw:
        return None
    s = str(raw).strip()
    if '/' in s:
        # M/D/YYYY H:M:S
        try:
            date_part, time_part = s.split(' ')
            return int(time_part.split(':')[0])
        except (ValueError, IndexError):
            return None
    if '-' in s:
        # YYYY-MM-DD H:M:S
        try:
            time_part = s.split(' ')[1]
            return int(time_part.split(':')[0])
        except (ValueError, IndexError):
            return None
    return None


# ============================================================
# 借阅画像：user -> {count, books}
# ============================================================

def _load_borrow_stats():
    """解析借阅记录：统计每个读者的借阅次数与书籍集合。"""
    stats = {}
    path = os.path.join(_DATA_DIR, 'borrow_real.csv')
    if not os.path.exists(path):
        return stats
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            uid = _clean_id(row.get('reader_id'))
            if not uid:
                continue
            title = (row.get('basic_title') or '').strip()
            entry = stats.setdefault(uid, {'count': 0, 'books': set()})
            entry['count'] += 1
            if title:
                entry['books'].add(title)
    return stats


# ============================================================
# 门禁画像：user -> {visits, total_hours, hour_hist[24]}
# ============================================================

def _load_visit_stats():
    """解析门禁进出记录：统计入馆次数、累计时长、入馆时段分布。"""
    stats = {}
    path = os.path.join(_DATA_DIR, 'visit_real.csv')
    if not os.path.exists(path):
        return stats
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            uid = _clean_id(row.get('CardId'))
            if not uid:
                continue
            entry = stats.setdefault(uid, {
                'visits': 0,
                'total_hours': 0.0,
                'hour_hist': [0] * 24,
            })
            entry['visits'] += 1
            entry['total_hours'] += _parse_hour_float(row.get('UseTime'))
            hour = _parse_datetime_hour(row.get('VisitTime'))
            if hour is not None:
                entry['hour_hist'][hour] += 1
    return stats


# ============================================================
# 预约画像：user -> {count, default_count, used_count, total_minutes, spaces, area_hist}
# ============================================================

def _load_reservation_stats():
    """解析座位预约记录：统计预约次数、违约次数、有效使用、时长、空间偏好。"""
    stats = {}
    path = os.path.join(_DATA_DIR, 'reservation_real.csv')
    if not os.path.exists(path):
        return stats
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            uid = _clean_id(row.get('学号'))
            if not uid:
                continue
            entry = stats.setdefault(uid, {
                'count': 0,
                'default_count': 0,
                'used_count': 0,
                'total_minutes': 0,
                'areas': set(),
            })
            entry['count'] += 1

            # 违约判定：未签到/违约类型非空
            default_type = (row.get('违约类型') or '').strip()
            if default_type and default_type != '未违约':
                entry['default_count'] += 1

            # 有效使用判定：使用状态为"已使用"
            use_status = (row.get('使用状态') or '').strip()
            if use_status == '已使用':
                entry['used_count'] += 1

            # 时长（分钟）
            try:
                minutes = int((row.get('使用时长') or '0').strip() or 0)
                entry['total_minutes'] += max(minutes, 0)
            except ValueError:
                pass

            # 空间区域偏好
            area = (row.get('空间区域') or '').strip()
            if area:
                entry['areas'].add(area)
    return stats


# ============================================================
# 对外统一入口（带缓存）
# ============================================================

@lru_cache(maxsize=1)
def _cached_borrow():
    return _load_borrow_stats()


@lru_cache(maxsize=1)
def _cached_visit():
    return _load_visit_stats()


@lru_cache(maxsize=1)
def _cached_reservation():
    return _load_reservation_stats()


def get_borrow_stats():
    return _cached_borrow()


def get_visit_stats():
    return _cached_visit()


def get_reservation_stats():
    return _cached_reservation()


# ============================================================
# 画像查询
# ============================================================

def get_user_profile(user_id):
    """获取单个用户的完整图书馆画像。

    返回结构：
        {
            'borrow_count': int, 'borrow_books': set,
            'visit_count': int, 'visit_hours': float, 'hour_hist': [24],
            'reserve_count': int, 'default_count': int, 'used_count': int,
            'reserve_minutes': int, 'areas': set,
            'signin_rate': float,   # 签到率 0~1
            'kekaoxing': float,   # 行为可靠性 0~1（签到率与守约率的复合）
            'has_data': bool,       # 是否命中真实数据
        }
    """
    uid = str(user_id).strip()
    borrow = get_borrow_stats().get(uid)
    visit = get_visit_stats().get(uid)
    reserve = get_reservation_stats().get(uid)

    profile = {
        'borrow_count': 0,
        'borrow_books': set(),
        'visit_count': 0,
        'visit_hours': 0.0,
        'hour_hist': [0] * 24,
        'reserve_count': 0,
        'default_count': 0,
        'used_count': 0,
        'reserve_minutes': 0,
        'areas': set(),
        'signin_rate': 0.0,
        'kekaoxing': 0.0,
        'has_data': False,
    }

    if borrow:
        profile['borrow_count'] = borrow['count']
        profile['borrow_books'] = borrow['books']
        profile['has_data'] = True

    if visit:
        profile['visit_count'] = visit['visits']
        profile['visit_hours'] = visit['total_hours']
        profile['hour_hist'] = visit['hour_hist']
        profile['has_data'] = True

    if reserve:
        profile['reserve_count'] = reserve['count']
        profile['default_count'] = reserve['default_count']
        profile['used_count'] = reserve['used_count']
        profile['reserve_minutes'] = reserve['total_minutes']
        profile['areas'] = reserve['areas']
        if reserve['count'] > 0:
            profile['signin_rate'] = round(reserve['used_count'] / reserve['count'], 4)
        profile['kekaoxing'] = round(max(0.0, 1 - reserve['default_count'] / max(reserve['count'], 1)), 4)
        profile['has_data'] = True

    return profile


def get_data_overview():
    """数据集概览（供管理看板使用）。"""
    borrow = get_borrow_stats()
    visit = get_visit_stats()
    reserve = get_reservation_stats()

    total_borrow = sum(v['count'] for v in borrow.values())
    total_visit = sum(v['visits'] for v in visit.values())
    total_reserve = sum(v['count'] for v in reserve.values())

    all_users = set(borrow.keys()) | set(visit.keys()) | set(reserve.keys())

    return {
        'borrow_users': len(borrow),
        'borrow_records': total_borrow,
        'visit_users': len(visit),
        'visit_records': total_visit,
        'reserve_users': len(reserve),
        'reserve_records': total_reserve,
        'total_users': len(all_users),
    }
