"""生成演示数据。

用法：python manage.py seed_demo
重复执行会先清空再重建，方便截图前反复调整数据。

数据设计成一套"大二学生期末周"的典型场景：几个备考伙伴、两个学习小组、
一批考研资料和一个话题广场，这样截图上不会显得空。
"""

import os
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User as AuthUser
from django.core.management.base import BaseCommand
from django.utils import timezone

from xueban.models import (
    User, ChatMessage, Task, StudyPartner, StudyStat, Topic, TopicComment,
    Group, GroupMember, GroupMessage, UploadedFile, Notification, Feedback,
)
from xueban.views.auth import hash_password
from xueban.library_score import calculate_single_user_score


class Command(BaseCommand):
    help = '生成演示数据，先清空再重建'

    def handle(self, *args, **options):
        self._clean()
        users = self._create_users()
        self._create_relations(users)
        self._create_groups(users)
        self._create_topics(users)
        self._create_chat(users)
        self._create_notifications(users)
        self._create_files(users)
        self._create_feedback(users)
        self.stdout.write(self.style.SUCCESS(f'演示数据完成，共 {User.objects.count()} 个用户'))

    def _clean(self):
        for model in (Feedback, Notification, UploadedFile, GroupMessage, GroupMember,
                      Group, TopicComment, Topic, ChatMessage, StudyPartner, Task,
                      StudyStat, User):
            model.objects.all().delete()
        AuthUser.objects.filter(username='admin').delete()

    def _create_users(self):
        # (昵称, 学号, 学院, 专业, 时间型, 节奏, 目标, 时长, MBTI, 规划, 状态)
        profile = [
            ('陈晨', '1', '计算机学院', '软件工程', 'early', 'high', 'exam', '3', 'INTJ', 'postgraduate', '学习中'),
            ('林晓', '2', '计算机学院', '计算机科学与技术', 'night', 'stable', 'postgraduate', '4', 'INFJ', 'postgraduate', '备考中'),
            ('苏小满', '3', '外国语学院', '英语', 'early', 'flexible', 'certificate', '2', 'ENFP', 'job', '学习中'),
            ('王浩然', '4', '经济管理学院', '金融学', 'night', 'high', 'exam', '4', 'ENTJ', 'abroad', '备考中'),
            ('周雨桐', '5', '法学院', '法学', 'flexible', 'stable', 'exam', '3', 'ISFJ', 'job', '学习中'),
            ('赵天翼', '6', '机械工程学院', '机械设计制造', 'early', 'high', 'exam', '5', 'ISTP', 'job', '备考中'),
            ('吴思远', '7', '电子信息学院', '通信工程', 'night', 'flexible', 'postgraduate', '2', 'INTP', 'postgraduate', '学习中'),
            ('郑可心', '8', '设计艺术学院', '视觉传达', 'flexible', 'stable', 'interest', '1', 'ESFP', 'startup', '学习中'),
            ('孙一鸣', '9', '理学院', '应用数学', 'early', 'high', 'exam', '4', 'INTJ', 'postgraduate', '备考中'),
            ('李佳怡', '10', '经济管理学院', '会计学', 'night', 'stable', 'certificate', '3', 'ISTJ', 'job', '学习中'),
            ('刘子轩', '11', '计算机学院', '人工智能', 'early', 'high', 'postgraduate', '4', 'ENTP', 'postgraduate', '备考中'),
            ('黄诗涵', '12', '外国语学院', '日语', 'flexible', 'flexible', 'interest', '2', 'ISFP', 'job', '学习中'),
        ]

        users = []
        for (nickname, sid, college, major, stt, sp, goal, dur, mbti, plan, status) in profile:
            u = User.objects.create(
                nickname=nickname,
                phone=f'138{int(sid):08d}',
                password=hash_password('demo123456'),
                student_id=sid,
                real_name=nickname,
                major=major,
                college=college,
                study_time_type=stt,
                study_pace=sp,
                current_goal=goal,
                daily_study_duration=dur,
                mbti=mbti,
                future_plan=plan,
                status=status,
                partner_score=calculate_single_user_score(int(sid)),
                is_verified=True,
            )
            StudyStat.objects.create(
                user=u,
                week_study_hours=10 + int(sid) * 3 % 20,
                completed_tasks=4 + int(sid) % 8,
                consecutive_checkins=2 + int(sid) % 10,
                partner_interactions=3 + int(sid) % 6,
            )
            # 每人几条任务，穿插完成与未完成（用学号奇偶让分布自然些）
            task_templates = [
                ('背 50 个英语单词', 'daily', True),
                ('刷线性代数第三章习题', 'once', int(sid) % 3 == 0),
                ('整理操作系统复习笔记', 'once', int(sid) % 4 == 0),
            ]
            for tname, repeat, done in task_templates:
                Task.objects.create(user=u, name=tname, is_completed=done, repeat_type=repeat)
            users.append(u)

        AuthUser.objects.create_superuser('admin', 'admin@zhixue.local', 'admin123')

        # 第一个学生账号（陈晨 13800000001）兼任平台管理员，
        # 便于登录 /admin-dashboard/ 演示管理看板，开箱即用
        users[0].role = 'admin'
        users[0].save(update_fields=['role'])
        self.stdout.write('  已创建 12 个学生用户 + 1 个后台管理员')
        self.stdout.write('  平台管理员：陈晨 13800000001 / demo123456')
        return users

    def _create_relations(self, users):
        # 结成 5 对搭子，加 2 条待处理的邀请
        pairs = [(0, 1), (2, 5), (4, 9), (6, 10), (7, 11)]
        for a, b in pairs:
            StudyPartner.objects.create(user=users[a], partner=users[b],
                                        match_rate=78 + (a + b) % 20, status='accepted')
        StudyPartner.objects.create(user=users[0], partner=users[3], match_rate=65, status='pending')
        StudyPartner.objects.create(user=users[8], partner=users[1], match_rate=70, status='pending')
        self.stdout.write('  已建立 5 对搭子关系 + 2 条待处理邀请')

    def _create_groups(self, users):
        g1 = Group.objects.create(
            name='考研数学刷题营', owner=users[1], invite_code='KYSX2026',
            description='每天一套真题，晚上八点对答案，进度互相监督',
            discussion_topic='线代 & 高数每日一题', notice='今晚八点腾讯会议对答案，别迟到', progress=65)
        g2 = Group.objects.create(
            name='期末冲刺互助组', owner=users[0], invite_code='QMCC8888',
            description='计算机学院期末周一起复习，共享资料都在群里',
            discussion_topic='操作系统 & 数据库重点整理', notice='周五晚图书馆三楼靠窗集合', progress=45)
        g3 = Group.objects.create(
            name='六级单词打卡群', owner=users[2], invite_code='LJ6DCK01',
            description='每天 50 词，群内打卡，缺卡发红包', notice='', progress=30)

        members = [(g1, 1, [6, 10, 11]), (g2, 0, [3, 5, 9, 7]), (g3, 2, [4, 8])]
        for group, owner_idx, ids in members:
            GroupMember.objects.create(group=group, user=users[owner_idx], role='owner', status='accepted')
            for i in ids:
                if i < len(users) and i != owner_idx:
                    GroupMember.objects.create(group=group, user=users[i], role='member', status='accepted')

        chat_lines = [
            (g1, users[6], '今天的真题大家做完了吗，我卡在第二道大题的积分解法上了'),
            (g1, users[1], '那道题用分部积分换两次就能出来，我把过程拍照发群里'),
            (g1, users[10], '收到，晚上对答案的时候我再讲一遍思路'),
            (g2, users[0], '操作系统第四章的进程调度算法我整理成表格了，发群共享'),
            (g2, users[5], '刚好需要，感谢！数据库的范式分解笔记我下午补上'),
            (g2, users[3], '我把历年期末卷按考点分了类，晚上发'),
            (g3, users[2], '今日打卡：50 词已背完，错题 6 个记录在小本本上'),
            (g3, users[4], '打卡 +1，今天的核心词汇好难，明天早点起来背'),
            (g3, users[8], '打卡，求明天的词表提前发'),
        ]
        for group, sender, content in chat_lines:
            GroupMessage.objects.create(group=group, sender=sender, content=content)
        self.stdout.write('  已创建 3 个学习小组及群聊')

    def _create_topics(self, users):
        topics = [
            ('期末复习互助', '大家期末周都是怎么安排作息和复习节奏的？我先分享一个番茄钟+周计划表的方法。', 18, 0),
            ('考研数学经验贴', '数一 130+ 学长经验：真题刷三遍，错题本按章节归类，考前只看错题。', 26, 1),
            ('图书馆座位预约攻略', '预约系统放号时间实测：每天 6:00 放号，提前 5 分钟守着成功率更高。', 15, 2),
            ('自学日语一年的心得', '从五十音到 N3 的路径，用的教材和 APP 都列出来了。', 9, 3),
            ('六级听力提分技巧', '精听 + 影子跟读，坚持一个月听力从 140 提到 180。', 21, 4),
        ]
        created = []
        for i, (title, content, count, author) in enumerate(topics):
            t = Topic.objects.create(title=title, creator=users[author], status='approved',
                                     participant_count=count, topic_rank=i + 1)
            created.append(t)
            for j in range(3):
                TopicComment.objects.create(
                    topic=t, user=users[(author + j + 1) % 12],
                    content=['学到了，这就去试', '同求，蹲一个后续更新', '感谢分享，收藏了'][j])
        Topic.objects.create(title='待审核示例话题', creator=users[0], status='pending',
                             participant_count=0, topic_rank=6)
        self.stdout.write('  已创建 5 个已审核话题 + 3 条评论/个 + 1 个待审核话题')

    def _create_chat(self, users):
        pairs = [(0, 1), (2, 5), (4, 9)]
        lines = {
            (0, 1): ['笔记整理好了，下午图书馆碰头？', '行，两点老位置', '我把数据库的重点画出来了，你过一眼'],
            (2, 5): ['明天的答辩材料还差一页，帮我看看？', '发我，我改完给你', '改好了，重点突出了你做的实验部分'],
            (4, 9): ['晚自习帮我占个座', '靠窗那个位子给你留了', '谢啦，带奶茶犒劳你'],
        }
        for (a, b), msgs in lines.items():
            for msg in msgs:
                ChatMessage.objects.create(sender=users[a], receiver=users[b], content=msg)
            ChatMessage.objects.create(sender=users[b], receiver=users[a], content='收到', is_read=True)
        self.stdout.write('  已创建 3 组私聊消息')

    def _create_notifications(self, users):
        Notification.objects.create(
            user=users[3], category='invite', title='新的搭子邀请',
            content='陈晨 想邀请你成为学习搭子', icon='invite')
        Notification.objects.create(
            user=users[0], category='group', title='入群申请',
            content='赵天翼 申请加入 期末冲刺互助组', icon='group')
        Notification.objects.create(
            user=users[1], category='upload', title='资料上传成功',
            content='你上传的 机器学习深度笔记2025新版.docx 已入库', icon='upload', is_read=True)
        Notification.objects.create(
            user=users[6], category='focus', title='专注时长记录',
            content='今日累计专注 2 小时，获得 6 积分', icon='focus')
        self.stdout.write('  已创建 4 条通知')

    def _create_files(self, users):
        shared = [
            ('shared/高数期末复习重点.pdf', '高数期末复习重点.pdf', 'pdf', True),
            ('shared/线代知识点总结.pdf', '线代知识点总结.pdf', 'pdf', True),
            ('shared/英语四六级核心词汇表.xlsx', '英语四六级核心词汇表.xlsx', 'xlsx', True),
            ('shared/Python编程实战练习.zip', 'Python编程实战练习.zip', 'zip', True),
            ('shared/机器学习深度笔记2025新版.docx', '机器学习深度笔记2025新版.docx', 'docx', True),
            ('shared/计算机网络期末复习.pptx', '计算机网络期末复习.pptx', 'pptx', True),
        ]
        for path, filename, ftype, public in shared:
            try:
                size = os.path.getsize(os.path.join(settings.MEDIA_ROOT, path))
            except OSError:
                size = 1024 * 512
            UploadedFile.objects.create(user=users[0], file=path, filename=filename,
                                        file_size=size, file_type=ftype, is_public=public,
                                        description='期末复习资料', uploaded_at=timezone.now() - timedelta(days=2))
        UploadedFile.objects.create(
            user=users[1], file='private/2/个人笔记.txt', filename='个人笔记.txt',
            file_size=2048, file_type='txt', is_public=False, description='数据库复习笔记')
        self.stdout.write('  已创建 6 条共享资料 + 1 条私有笔记')

    def _create_feedback(self, users):
        Feedback.objects.create(user=users[2], feedback_type='功能建议', rating=5,
                                content='希望小组里能支持上传文件夹，一次传一个压缩包有点麻烦',
                                contact='', created_at=timezone.now() - timedelta(days=1))
        Feedback.objects.create(user=users[7], feedback_type='体验反馈', rating=4,
                                content='匹配推荐很准，就是消息推送可以再及时一点', contact='13800000008')
        self.stdout.write('  已创建 2 条意见反馈')
