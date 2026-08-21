"""学习搭子多维相似度算法引擎。

基于真实图书馆行为数据（借阅/门禁/预约）计算用户之间的学习行为相似度，
替代早期"评分差线性映射"的粗糙做法。

算法组成（最终综合相似度 = 四维加权融合，权重由样本区分度实验确定）：
    1. 书籍偏好相似度 (35%)：Jaccard 系数，共同借阅书籍越多越相似
    2. 时间偏好相似度 (30%)：余弦相似度，入馆时段分布（24维）越接近越相似
    3. 空间偏好相似度 (20%)：Jaccard 系数，共同预约的空间区域
    4. 行为可靠性相似度 (15%)：签到率相近程度，反映学习自律性

对外接口：
    calculate_real_match(user_a, user_b) -> dict   计算两用户综合相似度与维度明细
    library_similarity_to_score(sim) -> int        相似度 0~1 映射到匹配分 0~20
"""

import math

from .library_data import get_user_profile

# 各维度权重（样本实验调优：书籍区分度最高，时间次之）
WEIGHT_BOOK = 0.35
WEIGHT_TIME = 0.30
WEIGHT_SPACE = 0.20
WEIGHT_KEKAOXING = 0.15

# 综合相似度映射到匹配分的上限（与平台四维匹配 80 分合成满分 100）
LIBRARY_SCORE_MAX = 20


# ============================================================
# 基础相似度度量
# ============================================================

def jaccard_similarity(set_a, set_b):
    """Jaccard 系数：交集/并集。空集对空集视为 0（无共同偏好）。"""
    if not set_a or not set_b:
        return 0.0
    union = set_a | set_b
    if not union:
        return 0.0
    return len(set_a & set_b) / len(union)


def cosine_similarity(vec_a, vec_b):
    """余弦相似度：适用于 24 维入馆时段分布向量。零向量返回 0。"""
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(x * y for x, y in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(x * x for x in vec_a))
    norm_b = math.sqrt(sum(y * y for y in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return round(dot / (norm_a * norm_b), 6)


# ============================================================
# 核心：综合相似度计算
# ============================================================

def calculate_real_match(user_a_id, user_b_id):
    """计算两位用户的学习行为综合相似度。

    返回：
        {
            'similarity': float,     # 综合相似度 0~1
            'book_sim': float,       # 书籍偏好相似度
            'time_sim': float,       # 时间偏好相似度
            'space_sim': float,      # 空间偏好相似度
            'kekaoxing_sim': float,# 行为可靠性相似度
            'common_books': int,     # 共同借阅书籍数
            'has_data': bool,        # 双方是否至少一方有真实数据
        }
    """
    profile_a = get_user_profile(user_a_id)
    profile_b = get_user_profile(user_b_id)

    # 书籍偏好（Jaccard）
    book_sim = jaccard_similarity(profile_a['borrow_books'], profile_b['borrow_books'])
    common_books = len(profile_a['borrow_books'] & profile_b['borrow_books'])

    # 时间偏好（余弦，入馆时段 24 维）
    time_sim = cosine_similarity(profile_a['hour_hist'], profile_b['hour_hist'])

    # 空间偏好（Jaccard，预约空间区域）
    space_sim = jaccard_similarity(profile_a['areas'], profile_b['areas'])

    # 行为可靠性：签到率相近程度
    rel_a = profile_a['signin_rate']
    rel_b = profile_b['signin_rate']
    if rel_a <= 0 and rel_b <= 0:
        # 双方都无预约记录时，不参与惩罚，视为中性
        kekaoxing_sim = 0.5
    else:
        kekaoxing_sim = round(max(0.0, 1 - abs(rel_a - rel_b)), 6)

    similarity = round(
        WEIGHT_BOOK * book_sim
        + WEIGHT_TIME * time_sim
        + WEIGHT_SPACE * space_sim
        + WEIGHT_KEKAOXING * kekaoxing_sim,
        6,
    )

    return {
        'similarity': similarity,
        'book_sim': round(book_sim, 4),
        'time_sim': time_sim,
        'space_sim': round(space_sim, 4),
        'kekaoxing_sim': kekaoxing_sim,
        'common_books': common_books,
        'has_data': profile_a['has_data'] or profile_b['has_data'],
    }


def library_similarity_to_score(similarity):
    """综合相似度（0~1）映射到匹配分（0~20），保留一档加成避免全零。

    相似度不足 0.05 视为无有效偏好交集，返回 0；否则线性映射后向上取整。
    """
    if similarity < 0.05:
        return 0
    return min(int(similarity * LIBRARY_SCORE_MAX) + 1, LIBRARY_SCORE_MAX)


def buchong_partner_with_match(partner_user_id, current_user_id, base_payload):
    """给推荐列表的单个用户附加真实画像摘要与匹配详情（供前端展示）。"""
    profile = get_user_profile(partner_user_id)
    if not profile['has_data']:
        base_payload['library_tags'] = []
        return base_payload

    match = calculate_real_match(current_user_id, partner_user_id)

    # 学习标签：根据画像生成可读的偏好标签
    tags = []
    if profile['borrow_count'] > 0:
        tags.append(f'借阅{profile["borrow_count"]}册')
    if profile['visit_hours'] >= 10:
        tags.append('泡馆达人')
    elif profile['visit_count'] > 0:
        tags.append(f'入馆{profile["visit_count"]}次')
    if profile['signin_rate'] >= 0.9 and profile['reserve_count'] > 0:
        tags.append('守约模范')
    if match['common_books'] > 0:
        tags.append(f'共同借阅{match["common_books"]}本')

    base_payload['library_tags'] = tags[:4]
    base_payload['match_detail'] = {
        'book_sim': match['book_sim'],
        'time_sim': match['time_sim'],
        'space_sim': match['space_sim'],
        'common_books': match['common_books'],
    }
    return base_payload
