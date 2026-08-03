import csv
import os

def parse_duration(duration_str):
    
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
        except:
            hours = 0
    return hours

def calculate_single_user_score(user_id):
    
    borrow_stats = {}
    access_stats = {}
    reservation_stats = {}
    
    
    borrow_file = os.path.join(os.path.dirname(__file__), '..', 'borrow.csv')
    if os.path.exists(borrow_file):
        with open(borrow_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    uid = int(row['ID'])
                    if uid not in borrow_stats:
                        borrow_stats[uid] = {'count': 0, 'books': set()}
                    borrow_stats[uid]['count'] += 1
                    borrow_stats[uid]['books'].add(row['书籍名'])
                except:
                    pass
    
    
    access_file = os.path.join(os.path.dirname(__file__), '..', 'access.csv')
    if os.path.exists(access_file):
        with open(access_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    uid = int(row['ID'])
                    if uid not in access_stats:
                        access_stats[uid] = {'visits': 0, 'total_duration': 0}
                    access_stats[uid]['visits'] += 1
                    access_stats[uid]['total_duration'] += parse_duration(row['入馆时长'])
                except:
                    pass
    
    
    reservation_file = os.path.join(os.path.dirname(__file__), '..', 'reservation.csv')
    if os.path.exists(reservation_file):
        with open(reservation_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    uid = int(row['ID'])
                    if uid not in reservation_stats:
                        reservation_stats[uid] = {'count': 0, 'default_count': 0, 'total_duration': 0}
                    reservation_stats[uid]['count'] += 1
                    if row.get('违约类型', '') == '违约':
                        reservation_stats[uid]['default_count'] += 1
                    reservation_stats[uid]['total_duration'] += parse_duration(row['使用时长'])
                except:
                    pass
    
    
    all_user_ids = set(borrow_stats.keys()) | set(access_stats.keys()) | set(reservation_stats.keys())
    
    if not all_user_ids:
        return 0.0
    
    
    max_borrow_count = max([s['count'] for s in borrow_stats.values()], default=1)
    max_access_visits = max([s['visits'] for s in access_stats.values()], default=1)
    max_access_duration = max([s['total_duration'] for s in access_stats.values()], default=1)
    max_reservation_count = max([s['count'] for s in reservation_stats.values()], default=1)
    max_reservation_duration = max([s['total_duration'] for s in reservation_stats.values()], default=1)
    
    
    borrow_score = 0
    if user_id in borrow_stats:
        borrow_score = (borrow_stats[user_id]['count'] / max_borrow_count) * 20
        book_variety = len(borrow_stats[user_id]['books']) / 24
        borrow_score += book_variety * 5
    
    access_score = 0
    if user_id in access_stats:
        visit_score = (access_stats[user_id]['visits'] / max_access_visits) * 15
        duration_score = (access_stats[user_id]['total_duration'] / max_access_duration) * 15
        access_score = visit_score + duration_score
    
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
    
    max_possible_score = 80
    score_diff = abs(score1 - score2)
    similarity = max(0, 1 - (score_diff / max_possible_score))
    return int(similarity * 25)
