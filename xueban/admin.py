"""管理后台注册。

列里放的都是后台排查问题常用的字段，展示就按默认表格来，没做太多定制。
"""

from django.contrib import admin

from .models import (
    User, ChatMessage, Task, StudyPartner, StudyStat, Topic, TopicComment,
    Group, GroupMember, GroupMessage, UploadedFile, Notification, Feedback,
    Post, PostComment, PostLike, UserReport, UserBlock, FocusRecord,
)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'nickname', 'phone', 'college', 'major', 'points', 'partner_score', 'created_at')
    search_fields = ('nickname', 'phone', 'student_id', 'real_name')
    list_filter = ('college', 'is_verified', 'is_hidden')


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'sender', 'receiver', 'is_read', 'created_at')
    search_fields = ('content',)
    list_filter = ('is_read',)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'name', 'is_completed', 'repeat_type', 'created_at')


@admin.register(StudyPartner)
class StudyPartnerAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'partner', 'match_rate', 'status', 'created_at')
    search_fields = ('user__nickname', 'partner__nickname')
    list_filter = ('status',)


@admin.register(StudyStat)
class StudyStatAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'week_study_hours', 'completed_tasks', 'consecutive_checkins')


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'creator', 'participant_count', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(TopicComment)
class TopicCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'topic', 'user', 'created_at')
    search_fields = ('content',)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'owner', 'invite_code', 'progress', 'created_at')
    search_fields = ('name', 'invite_code')
    list_filter = ('progress',)


@admin.register(GroupMember)
class GroupMemberAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'user', 'role', 'status', 'joined_at')


@admin.register(GroupMessage)
class GroupMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'sender', 'created_at')


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'filename', 'file_size', 'is_public', 'uploaded_at')
    list_filter = ('is_public', 'file_type')
    search_fields = ('filename', 'description')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'category', 'title', 'is_read', 'created_at')
    list_filter = ('category', 'is_read')
    search_fields = ('title', 'content')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'feedback_type', 'rating', 'created_at')
    list_filter = ('feedback_type', 'rating')
    search_fields = ('content', 'contact')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'category', 'likes_count', 'comments_count', 'views_count', 'is_pinned', 'created_at')
    search_fields = ('title', 'content')
    list_filter = ('category', 'is_pinned')


@admin.register(PostComment)
class PostCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'author', 'content', 'created_at')


@admin.register(PostLike)
class PostLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'user', 'created_at')


@admin.register(UserReport)
class UserReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reporter', 'target_user', 'report_type', 'status', 'created_at')
    list_filter = ('status', 'report_type')
    search_fields = ('description',)


@admin.register(UserBlock)
class UserBlockAdmin(admin.ModelAdmin):
    list_display = ('id', 'blocker', 'blocked', 'created_at')


@admin.register(FocusRecord)
class FocusRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'duration_minutes', 'subject', 'status', 'created_at')
    list_filter = ('status', 'subject')
