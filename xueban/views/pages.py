"""页面渲染视图。绝大多数只是简单的模板响应，不含业务逻辑。

例外是 admin_dashboard：进门前要确认是管理员，否则直接踹回登录页。
"""

from django.shortcuts import redirect, render

from ..models import User


def index(request):
    return render(request, 'index.html')


def dashboard(request):
    return render(request, 'dashboard.html')


def find_partner(request):
    return render(request, 'find_partner.html')


def study_partner(request):
    return render(request, 'study_partner.html')


def my_group(request):
    return render(request, 'my_group.html')


def post_square(request):
    return render(request, 'post_square.html')


def topic_square(request):
    return render(request, 'topic_square.html')


def growth_track(request):
    return render(request, 'growth_track.html')


def resource_station(request):
    return render(request, 'resource_station.html')


def settings_view(request):
    return render(request, 'settings.html')


def resource_explore(request):
    return render(request, 'resource_explore.html')


def login_view(request):
    return render(request, 'login.html')


def register_step1(request):
    return render(request, 'register_step1.html')


def register_step2(request):
    return render(request, 'register_step2.html')


def register_step3(request):
    return render(request, 'register_step3.html')


def help_guide(request):
    return render(request, 'help_guide.html')


def help_faq(request):
    return render(request, 'help_faq.html')


def help_feedback(request):
    return render(request, 'help_feedback.html')


# 首页页脚的四个静态说明页，共用一个模板，内容由各自的视图传入
def help_about(request):
    return render(request, 'help_info.html', {
        'info_title': '平台介绍',
        'info_updated': '2026-06',
        'info_sections': [
            {
                'heading': '我们是谁',
                'paragraphs': [
                    '挚学（BuddyMatcher）是面向大学生的学习伙伴智能匹配平台。 '
                    '我们发现不少同学有"想找人一起自习却找不到合拍搭子"的困扰：'
                    '一个人学习容易松懈，社交软件里又很难遇到同目标、同节奏的伙伴。',
                    '挚学把这件事变成了产品：注册时收集学习画像（作息类型、学习节奏、'
                    '当前目标、MBTI 等），再结合真实图书馆行为数据计算搭子评分，'
                    '为你推荐最合拍的学习伙伴。',
                ],
            },
            {
                'heading': '核心能力',
                'paragraphs': [
                    '智能匹配：基于图书馆借阅、门禁、预约数据与学习画像的多维相似度算法，'
                    '把"谁和我最像"量化成看得见的匹配度。',
                    '协作闭环：从搭子邀请、私信聊天、AI 助学答疑，到学习小组、群聊协作，'
                    '覆盖找搭子到一起学的完整链路。',
                    '成长记录：专注计时、任务打卡、积分激励与成长轨迹图表，让每一天的'
                    '努力都留下痕迹。',
                ],
            },
            {
                'heading': '适用场景',
                'paragraphs': [
                    '期末周的结伴复习、考研备考的互相监督、四六级打卡、竞赛组队，'
                    '只要你想找人一起学，都可以来挚学。',
                ],
            },
        ],
    })


def help_contact(request):
    return render(request, 'help_info.html', {
        'info_title': '联系我们',
        'info_updated': '2026-06',
        'info_sections': [
            {
                'heading': '意见反馈',
                'paragraphs': [
                    '产品内"帮助中心 → 意见反馈"提交表单，我们会定期查看每一条反馈，'
                    '功能建议被采纳后会在版本更新说明中致谢。',
                ],
            },
            {
                'heading': '问题举报',
                'paragraphs': [
                    '遇到骚扰、垃圾广告等违规行为，请在对方的资料页点击"举报"，'
                    '管理员会尽快核实处理，处理结果会以站内通知告知举报人。',
                ],
            },
            {
                'heading': '其他渠道',
                'paragraphs': [
                    '校园服务邮箱：support@zhixue.example.edu.cn',
                    '工作时间：周一至周五 9:00 - 18:00（寒暑假除外）。',
                ],
            },
        ],
    })


def help_privacy(request):
    return render(request, 'help_info.html', {
        'info_title': '隐私政策',
        'info_updated': '2026-06',
        'info_sections': [
            {
                'heading': '我们收集哪些信息',
                'paragraphs': [
                    '账号信息：手机号、昵称、密码（加密存储）以及注册时自愿填写的'
                    '学号、学院、专业、学习画像等资料。',
                    '行为信息：专注时长、任务打卡、资源上传等平台内产生的学习行为记录。',
                    '图书馆数据：仅在您开启"高安全社交计划"后，才会读取图书馆借阅与'
                    '门禁数据用于搭子评分，可随时在设置中关闭。',
                ],
            },
            {
                'heading': '信息如何使用',
                'paragraphs': [
                    '学习画像与图书馆数据仅用于搭子匹配与评分计算，不用于任何其他用途。',
                    '资料可见性支持"所有人 / 仅学习搭子 / 仅自己"三档，您可以在'
                    '个人设置中随时调整。',
                    '您可以随时开启隐身模式，隐身期间不会被推荐给其他用户。',
                ],
            },
            {
                'heading': '信息如何保护',
                'paragraphs': [
                    '密码采用加盐哈希存储，平台任何人（包括管理员）都无法查看明文。',
                    '上传的私有文件仅本人可见，公开与否完全由您控制。',
                    '注销账号可联系管理员处理，相关数据将被删除。',
                ],
            },
        ],
    })


def help_terms(request):
    return render(request, 'help_info.html', {
        'info_title': '用户协议',
        'info_updated': '2026-06',
        'info_sections': [
            {
                'heading': '账号规范',
                'paragraphs': [
                    '注册账号需使用真实有效的手机号，一人一号，不得转借他人使用。',
                    '请妥善保管密码，因账号保管不善造成的损失由您自行承担。',
                ],
            },
            {
                'heading': '社区行为规范',
                'paragraphs': [
                    '禁止发布违法违规、垃圾广告、辱骂骚扰等内容，违规内容将被删除，'
                    '情节严重者账号将被封禁。',
                    '话题与帖子发布后需经管理员审核，审核结果会通过站内通知告知。',
                    '请尊重他人劳动成果，转载分享的学习资料请注明来源。',
                ],
            },
            {
                'heading': '服务说明',
                'paragraphs': [
                    '本平台为校园学习互助工具，匹配结果仅供参考，学习效果取决于您和'
                    '搭子的共同努力。',
                    '平台会持续迭代功能，重大变更会提前通过站内公告通知。',
                ],
            },
        ],
    })


def chat_view(request):
    return render(request, 'chat.html')


def admin_dashboard(request):
    """管理看板页面：未登录跳登录页，登录了但不是管理员给个提示页。

    页面本身只做身份门槛，具体数据由页内的 admin API 拉取，
    那边还会再做一次接口级校验，两层把关。
    """
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('/login/?next=/admin-dashboard/')

    role = User.objects.filter(id=user_id).values_list('role', flat=True).first()
    if role != 'admin':
        return render(request, 'help_info.html', {
            'info_title': '无权访问',
            'info_updated': '',
            'info_sections': [
                {
                    'heading': '这是管理员专区',
                    'paragraphs': [
                        '管理看板只对平台管理员开放，您当前登录的账号没有管理员权限。',
                        '如果您认为这是误判，请联系平台管理员核实账号角色。',
                        '点击右上角返回，可回到您自己的工作台继续使用。',
                    ],
                },
            ],
        }, status=403)

    return render(request, 'admin_dashboard.html')
