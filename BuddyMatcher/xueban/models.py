from django.db import models


class User(models.Model):
    
    
    nickname = models.CharField(max_length=20, verbose_name='用户昵称')
    password = models.CharField(max_length=128, verbose_name='登录密码')
    phone = models.CharField(max_length=11, unique=True, verbose_name='手机号')
    email = models.EmailField(max_length=254, blank=True, null=True, verbose_name='邮箱')

    
    student_id = models.CharField(max_length=20, blank=True, null=True, verbose_name='学号')
    real_name = models.CharField(max_length=50, blank=True, null=True, verbose_name='真实姓名')
    is_verified = models.BooleanField(default=False, verbose_name='是否认证')
    major = models.CharField(max_length=50, blank=True, null=True, verbose_name='专业')
    college = models.CharField(max_length=50, blank=True, null=True, verbose_name='学院')

    
    STUDY_TIME_CHOICES = [
        ('early', '早起型'),
        ('night', '夜猫子型'),
        ('flexible', '灵活型'),
    ]
    study_time_type = models.CharField(max_length=20, choices=STUDY_TIME_CHOICES, blank=True, null=True, verbose_name='学习时间类型')

    STUDY_PACE_CHOICES = [
        ('high', '高频'),
        ('stable', '稳定'),
        ('flexible', '弹性'),
    ]
    study_pace = models.CharField(max_length=20, choices=STUDY_PACE_CHOICES, blank=True, null=True, verbose_name='偏好学习节奏')

    GOAL_CHOICES = [
        ('exam', '期末冲刺'),
        ('postgraduate', '考研'),
        ('certificate', '考证'),
        ('interest', '兴趣学习'),
        ('other', '其他'),
    ]
    current_goal = models.CharField(max_length=20, choices=GOAL_CHOICES, blank=True, null=True, verbose_name='当下目标')

    STUDY_DURATION_CHOICES = [
        ('1', '<1小时'),
        ('2', '1-2小时'),
        ('3', '2-4小时'),
        ('4', '4-6小时'),
        ('5', '>6小时'),
    ]
    daily_study_duration = models.CharField(max_length=10, choices=STUDY_DURATION_CHOICES, blank=True, null=True, verbose_name='每日平均自习时长')

    MBTI_CHOICES = [
        ('INTJ', 'INTJ'), ('INTP', 'INTP'), ('ENTJ', 'ENTJ'), ('ENTP', 'ENTP'),
        ('INFJ', 'INFJ'), ('INFP', 'INFP'), ('ENFJ', 'ENFJ'), ('ENFP', 'ENFP'),
        ('ISTJ', 'ISTJ'), ('ISFJ', 'ISFJ'), ('ESTJ', 'ESTJ'), ('ESFJ', 'ESFJ'),
        ('ISTP', 'ISTP'), ('ISFP', 'ISFP'), ('ESTP', 'ESTP'), ('ESFP', 'ESFP'),
    ]
    mbti = models.CharField(max_length=4, choices=MBTI_CHOICES, blank=True, null=True, verbose_name='MBTI')

    FUTURE_PLAN_CHOICES = [
        ('postgraduate', '考研'),
        ('job', '就业'),
        ('abroad', '出国'),
        ('startup', '创业'),
        ('undecided', '待定'),
    ]
    future_plan = models.CharField(max_length=20, choices=FUTURE_PLAN_CHOICES, blank=True, null=True, verbose_name='未来打算')

    
    status = models.CharField(max_length=50, blank=True, null=True, verbose_name='当前状态')

    
    avatar = models.TextField(blank=True, null=True, verbose_name='头像数据')

    
    points = models.FloatField(default=20.0, verbose_name='积分')
    partner_score = models.FloatField(default=0.0, verbose_name='搭子评分')

    
    daily_upload_points = models.FloatField(default=0.0, verbose_name='今日上传获得积分')
    daily_focus_points = models.FloatField(default=0.0, verbose_name='今日专注获得积分')
    last_points_update = models.DateField(null=True, blank=True, verbose_name='最后积分更新日期')

    
    is_hidden = models.BooleanField(default=False, verbose_name='隐身模式')
    friend_only = models.BooleanField(default=False, verbose_name='仅好友可见')
    library_data_enabled = models.BooleanField(default=True, verbose_name='参加高安全社交计划')

    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'
        db_table = 'user'

    def __str__(self):
        return self.nickname


class ChatMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', db_index=True, verbose_name='发送者')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages', db_index=True, verbose_name='接收者')
    content = models.TextField(verbose_name='消息内容')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '聊天消息'
        verbose_name_plural = '聊天消息'
        db_table = 'chat_message'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.nickname} -> {self.receiver.nickname}: {self.content[:20]}"


class Task(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True, verbose_name='用户')
    name = models.CharField(max_length=100, verbose_name='任务名称')
    is_completed = models.BooleanField(default=False, verbose_name='是否完成')
    repeat_type = models.CharField(max_length=10, choices=[('daily', '每日'), ('once', '单次')], default='once', verbose_name='重复类型')
    repeat_interval = models.IntegerField(default=1, verbose_name='重复间隔')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '任务'
        verbose_name_plural = '任务'
        db_table = 'task'

    def __str__(self):
        return self.name


class StudyPartner(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_partner_requests', db_index=True, verbose_name='发起用户')
    partner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_partner_requests', db_index=True, verbose_name='目标用户')
    match_rate = models.IntegerField(default=0, verbose_name='匹配度')
    status = models.CharField(max_length=10, choices=[('pending', '待处理'), ('accepted', '已接受'), ('rejected', '已拒绝')], default='pending', verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '学习伙伴'
        verbose_name_plural = '学习伙伴'
        unique_together = ('user', 'partner')
        db_table = 'study_partner'

    def __str__(self):
        return f"{self.user.nickname} -> {self.partner.nickname}"


class StudyStat(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    week_study_hours = models.IntegerField(default=0, verbose_name='本周学习时长')
    completed_tasks = models.IntegerField(default=0, verbose_name='完成任务数')
    consecutive_checkins = models.IntegerField(default=0, verbose_name='连续打卡')
    partner_interactions = models.IntegerField(default=0, verbose_name='伙伴互动')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '学习统计'
        verbose_name_plural = '学习统计'
        db_table = 'study_stat'

    def __str__(self):
        return f"{self.user.nickname}的学习统计"


class Topic(models.Model):
    title = models.CharField(max_length=100, verbose_name='话题标题')
    participant_count = models.IntegerField(default=0, verbose_name='参与人数')
    topic_rank = models.IntegerField(default=0, verbose_name='排名')
    status = models.CharField(max_length=10, choices=[('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')], default='approved', verbose_name='状态')
    creator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_topics', verbose_name='创建者')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '话题'
        verbose_name_plural = '话题'
        db_table = 'topic'

    def __str__(self):
        return self.title


class TopicComment(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='comments', db_index=True, verbose_name='话题')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='topic_comments', db_index=True, verbose_name='用户')
    content = models.TextField(verbose_name='评论内容')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '话题评论'
        verbose_name_plural = '话题评论'
        db_table = 'topic_comment'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.user.nickname}: {self.content[:20]}'


class Group(models.Model):
    name = models.CharField(max_length=100, verbose_name='小组名称')
    description = models.TextField(blank=True, null=True, verbose_name='小组描述')
    invite_code = models.CharField(max_length=20, unique=True, verbose_name='邀请码')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_groups', verbose_name='创建者')
    discussion_topic = models.CharField(max_length=255, blank=True, null=True, verbose_name='讨论主题')
    notice = models.TextField(blank=True, null=True, verbose_name='置顶通知')
    progress = models.IntegerField(default=0, verbose_name='进度')
    max_members = models.IntegerField(default=10, verbose_name='最大成员数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '小组'
        verbose_name_plural = '小组'
        db_table = 'group'

    def __str__(self):
        return self.name


class GroupMember(models.Model):
    ROLE_CHOICES = [
        ('owner', '创建者'),
        ('admin', '管理员'),
        ('member', '成员'),
    ]
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('accepted', '已接受'),
        ('rejected', '已拒绝'),
    ]

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='members', db_index=True, verbose_name='小组')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='group_memberships', db_index=True, verbose_name='用户')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member', verbose_name='角色')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='accepted', verbose_name='状态')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')

    class Meta:
        verbose_name = '小组成员'
        verbose_name_plural = '小组成员'
        unique_together = ('group', 'user')
        db_table = 'group_member'

    def __str__(self):
        return f"{self.user.nickname} - {self.group.name}"


class GroupMessage(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='messages', db_index=True, verbose_name='小组')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='group_messages', db_index=True, verbose_name='发送者')
    content = models.TextField(verbose_name='消息内容')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '小组消息'
        verbose_name_plural = '小组消息'
        db_table = 'group_message'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.nickname} in {self.group.name}: {self.content[:20]}"


class UploadedFile(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True, verbose_name='上传用户')
    file = models.FileField(upload_to='uploads/%Y/%m/%d/', verbose_name='文件')
    filename = models.CharField(max_length=255, verbose_name='原始文件名')
    file_size = models.IntegerField(verbose_name='文件大小(字节)')
    file_type = models.CharField(max_length=50, verbose_name='文件类型')
    description = models.CharField(max_length=255, blank=True, null=True, verbose_name='文件描述')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='上传时间')

    class Meta:
        verbose_name = '上传文件'
        verbose_name_plural = '上传文件'
        db_table = 'uploaded_file'

    def __str__(self):
        return self.filename


class Notification(models.Model):
    CATEGORY = (
        ('invite', '邀请通知'),
        ('group', '小组通知'),
        ('message', '留言通知'),
        ('gift', '积分通知'),
        ('upload', '上传通知'),
        ('focus', '专注通知'),
        ('system', '系统通知'),
        ('course', '课程通知'),
        ('interaction', '互动通知'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', db_index=True, verbose_name='接收用户')
    category = models.CharField(max_length=20, choices=CATEGORY, verbose_name='通知类型')
    title = models.CharField(max_length=255, verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    icon = models.CharField(max_length=20, default='', verbose_name='图标')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    related_id = models.IntegerField(default=0, verbose_name='关联ID')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '通知'
        verbose_name_plural = '通知'
        db_table = 'notification'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.nickname} - {self.title}"


class Feedback(models.Model):
    """用户意见反馈。评级 1-5 星，type 是前端选的反馈分类。

    起初只是想给帮助页一个能跑的接口，后来发现反馈对迭代挺有用，
    就正式建了表存起来，管理员在后台能看到原始记录。
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedbacks', verbose_name='反馈用户')
    feedback_type = models.CharField(max_length=20, default='其他', verbose_name='反馈类型')
    content = models.TextField(verbose_name='反馈内容')
    rating = models.IntegerField(default=5, verbose_name='满意度评分')
    contact = models.CharField(max_length=100, blank=True, null=True, verbose_name='联系方式')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')

    class Meta:
        verbose_name = '意见反馈'
        verbose_name_plural = '意见反馈'
        db_table = 'feedback'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.nickname}({self.rating}星): {self.content[:20]}"