"""图书馆行为分算法（五维模型）的单元测试。

用一套手工构造的小数据集把每个维度的规则分别钉死：
借阅线性累积不封顶、假入馆剔除、变异系数扣分、违约惩罚、
出席率扣分、长时预约加分、总分突破 100 以及无数据用户兜底。
"""

import csv

import pytest

from xueban.library_score import (
    calculate_score_detail,
    calculate_single_user_score,
    calculate_partner_score_similarity,
)

# 全站到馆最旺的连续 3 个月固定在 2026-05/06/07，其余月份的记录不参与变异系数扣分
PEAK_MONTHS = ['10/5/2026 08:00:00', '10/6/2026 08:00:00', '10/7/2026 08:00:00']
OFF_MONTH = '15/1/2026 08:00:00'


def _write(path, header, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _visit_row(uid, when, use_time):
    return [uid, when, use_time]


def _res_row(uid, minutes, dtype='未违约', status='已使用'):
    return [uid, '图文信息中心-四楼-研习区', minutes, dtype, status]


def _build_dataset(base):
    base.mkdir(parents=True, exist_ok=True)
    visits = []
    reservations = []
    borrows = []

    # u1 稳定到馆：3 个月每月 10 次、每次 1h，波动为零
    for i, month in enumerate(PEAK_MONTHS):
        for _ in range(10):
            visits.append(_visit_row('1001', month, '1.0'))

    # u2 波动到馆：总量同为 34 次但集中在一个月，变异系数爆表
    for _ in range(30):
        visits.append(_visit_row('1002', PEAK_MONTHS[0], '1.0'))
    for month in PEAK_MONTHS[1:]:
        for _ in range(2):
            visits.append(_visit_row('1002', month, '1.0'))

    # u3 违约用户：6 次正常使用 + 4 次未签退违约
    for _ in range(30):
        visits.append(_visit_row('1003', PEAK_MONTHS[0], '1.0'))
    for _ in range(6):
        reservations.append(_res_row('1003', '60'))
    for _ in range(4):
        reservations.append(_res_row('1003', '', dtype='未签退', status='已关闭'))

    # u4 守约对照：同样 6 次使用，另外 4 次只是关闭，零违约零取消
    for _ in range(30):
        visits.append(_visit_row('1004', PEAK_MONTHS[0], '1.0'))
    for _ in range(6):
        reservations.append(_res_row('1004', '60'))
    for _ in range(4):
        reservations.append(_res_row('1004', '', status='已关闭'))

    # u5 低出席率：100 次使用 + 50 次用户取消，出席率 66.7% 扣 20 分
    for _ in range(100):
        reservations.append(_res_row('1005', '60'))
    for _ in range(50):
        reservations.append(_res_row('1005', '', status='用户取消'))

    # u6 长时预约：单次 400 分钟（6-8h 档）触发 +0.24 加分
    reservations.append(_res_row('1006', '400'))

    # u7 借阅大户：40 册远超 34 册满分线
    for i in range(40):
        borrows.append(['韧性', '1007', '2026-05-01 10:00:00', ' '])

    # u8 满分样本：各项全部顶格，验证总分封顶 100
    for i, month in enumerate(PEAK_MONTHS):
        n = [167, 167, 166][i]
        for _ in range(n):
            visits.append(_visit_row('1008', month, '12.0'))
    for _ in range(140):
        reservations.append(_res_row('1008', '600'))
    for i in range(40):
        borrows.append(['韧性', '1008', '2026-05-01 10:00:00', ' '])

    # u9 拉高 5-7 月的全站热度，确保变异系数窗口钉在这三个月
    for i, month in enumerate(PEAK_MONTHS):
        for _ in range([34, 33, 33][i]):
            visits.append(_visit_row('1009', month, '0.5'))

    # u10 假入馆：3 条记录里 2 条没有出馆时长，只有 1 条算数
    visits.append(_visit_row('1010', OFF_MONTH, ''))
    visits.append(_visit_row('1010', OFF_MONTH, ''))
    visits.append(_visit_row('1010', OFF_MONTH, '1.0'))

    _write(str(base / 'visit_real.csv'), ['CardId', 'VisitTime', 'UseTime'], visits)
    _write(str(base / 'borrow_real.csv'),
           ['basic_title', 'reader_id', 'borrow_time', 'return_time'], borrows)
    _write(str(base / 'reservation_real.csv'),
           ['学号', '空间区域', '使用时长', '违约类型', '使用状态'], reservations)


@pytest.fixture
def dataset(tmp_path):
    _build_dataset(tmp_path)
    return str(tmp_path)


def test_no_data_user_gets_zero(dataset):
    assert calculate_single_user_score('9999', data_dir=dataset) == 0.0


def test_fake_visits_are_excluded(dataset):
    d = calculate_score_detail('1010', data_dir=dataset)
    assert d['visit_count'] == pytest.approx(0.218)   # 只算了 1 次真入馆
    assert d['visit_hours'] == pytest.approx(0.068)   # 1.0h，且月份不在扣分窗口


def test_visit_stability_penalty(dataset):
    stable = calculate_score_detail('1001', data_dir=dataset)
    unstable = calculate_score_detail('1002', data_dir=dataset)
    # 同量级到馆，波动大的用户时间维度被扣满 20 分直接归零
    assert stable['visit_hours'] == pytest.approx(30 * 0.068)
    assert unstable['visit_hours'] == 0.0
    assert calculate_single_user_score('1001', data_dir=dataset) > \
        calculate_single_user_score('1002', data_dir=dataset)


def test_default_penalty_kicks_in(dataset):
    honest = calculate_score_detail('1004', data_dir=dataset)
    violator = calculate_score_detail('1003', data_dir=dataset)
    assert honest['reserve_count'] == pytest.approx(6 * 0.74)
    # 单次违约至少扣 2.5，4 次至少 10 分，把 4.44 的子分直接扣穿
    assert violator['reserve_count'] == 0.0


def test_attendance_rate_penalty(dataset):
    d = calculate_score_detail('1005', data_dir=dataset)
    # 出席率 2/3，相比 90% 低了 8 档（每 3 个百分点一档），扣 20 分
    assert d['reserve_count'] == pytest.approx(100 * 0.74 - 20)
    assert d['reserve_time'] == pytest.approx(100 * 60 * 0.00136)


def test_long_reservation_bonus(dataset):
    d = calculate_score_detail('1006', data_dir=dataset)
    assert d['reserve_time'] == pytest.approx(400 * 0.00136 + 0.24)
    assert d['reserve_count'] == pytest.approx(0.74)


def test_borrow_dimension_uncapped(dataset):
    d = calculate_score_detail('1007', data_dir=dataset)
    # 40 册 × 3.0 = 120，超出原 100 封顶也照常线性累积
    assert d['borrow'] == pytest.approx(120.0)
    assert d['total'] == pytest.approx(24.0)


def test_total_score_exceeds_100(dataset):
    # 全年量级的重度用户，五维子分全部超过 100，总分线性放大到 170+
    d = calculate_score_detail('1008', data_dir=dataset)
    assert d['visit_hours'] == pytest.approx(6000 * 0.068)      # 408
    assert d['visit_count'] == pytest.approx(500 * 0.218)       # 109
    assert d['reserve_time'] == pytest.approx(84000 * 0.00136 + 30)
    assert d['reserve_count'] == pytest.approx(140 * 0.74)
    assert d['borrow'] == pytest.approx(120.0)
    assert d['total'] == pytest.approx(176.97)
    assert d['total'] > 100


def test_similarity_mapping():
    assert calculate_partner_score_similarity(100, 100) == 25
    # 分母取两人较高分：80 vs 60 → 1-20/80=0.75 → 18
    assert calculate_partner_score_similarity(80, 60) == 18
    assert calculate_partner_score_similarity(100, 0) == 0
    # 超 100 的分数之间依然有区分度：150 vs 160 → 1-10/160 → 23
    assert calculate_partner_score_similarity(150, 160) == 23
