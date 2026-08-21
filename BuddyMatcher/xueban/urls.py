"""学伴应用路由。

URL 路径从第一个版本就没动过，前端 api.js 和页面模板都按这套路径调，
所以重构时只换了函数名和模块归属，路径保持原样。
"""

from django.urls import path

from .views.pages import (
    index, dashboard, find_partner, study_partner, my_group, post_square,
    growth_track, resource_station, settings_view,
    resource_explore, login_view, register_step1, register_step2,
    register_step3, help_guide, help_faq, help_feedback, help_about,
    help_contact, help_privacy, help_terms, chat_view, admin_dashboard,
)
from .views.auth import (
    authenticate_account, create_learner_account, destroy_session,
    reset_account_password, send_reset_code, reset_forgotten_password,
)
from .views.profile import fetch_learner_profile, update_learner_profile
from .views.tasks import (
    fetch_learning_tasks, create_learning_task, refresh_learning_task,
    remove_learning_task,
)
from .views.partners import (
    fetch_partner_list, fetch_partner_detail, recommend_study_buddies,
    send_buddy_invite, fetch_pending_invites, handle_buddy_invite,
    jiesan_partner_link, refresh_partner_score,
)
from .views.chat import (
    fetch_chat_history, send_chat_message, fetch_recent_conversations,
    mark_chat_read,
)
from .views.ai_chat import (
    ask_ai_assistant, ai_status, admin_get_ai_config, admin_save_ai_config,
)
from .views.study import fetch_growth_stats, record_focus_minutes
from .views.groups import (
    fetch_my_groups, fetch_group_detail, create_study_group,
    join_group_by_code, apply_to_join_group, leave_study_group,
    fetch_group_chat, send_group_chat, manage_group_member,
)
from .views.post_square import (
    fetch_post_feed, create_post, fetch_post_detail, create_post_comment,
    toggle_post_like, delete_post,
    fetch_topic_board, publish_topic,
    fetch_pending_topics, approve_topic, reject_topic,
)
from .views.reports import (
    report_user, block_user, fetch_blocked_users,
)
from .views.resources import (
    upload_resource, fetch_my_resources, fetch_public_resources,
    remove_resource, send_file_in_chat, download_resource, update_resource_public,
)
from .views.gifts import send_buddy_gift
from .views.notifications import (
    fetch_notification_inbox, mark_notification_read, clear_notification_inbox,
)
from .views.feedback import submit_feedback
from .views.admin_api import (
    admin_overview, admin_recent_users, admin_todos, admin_library_stats,
    admin_process_report, admin_user_list, admin_reset_user_password,
    admin_toggle_user_disabled, admin_post_list, admin_delete_post,
    admin_toggle_post_pinned,
)


urlpatterns = [
    # 页面路由
    path('', index, name='index'),
    path('dashboard/', dashboard, name='dashboard'),
    path('find-partner/', find_partner, name='find_partner'),
    path('study-partner/', study_partner, name='study_partner'),
    path('my-group/', my_group, name='my_group'),
    path('post-square/', post_square, name='post_square'),
    path('growth-track/', growth_track, name='growth_track'),
    path('resource-station/', resource_station, name='resource_station'),
    path('settings/', settings_view, name='settings'),
    path('resource-explore/', resource_explore, name='resource_explore'),
    path('login/', login_view, name='login_view'),
    path('register/step1/', register_step1, name='register_step1'),
    path('register/step2/', register_step2, name='register_step2'),
    path('register/step3/', register_step3, name='register_step3'),
    path('help/guide/', help_guide, name='help_guide'),
    path('help/faq/', help_faq, name='help_faq'),
    path('help/feedback/', help_feedback, name='help_feedback'),
    path('help/about/', help_about, name='help_about'),
    path('help/contact/', help_contact, name='help_contact'),
    path('help/privacy/', help_privacy, name='help_privacy'),
    path('help/terms/', help_terms, name='help_terms'),
    path('chat/', chat_view, name='chat_view'),
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),

    # 用户认证
    path('api/login/', authenticate_account, name='api_login'),
    path('api/register/', create_learner_account, name='api_register'),
    path('api/logout/', destroy_session, name='api_logout'),
    path('api/user/info/', fetch_learner_profile, name='api_get_user_info'),
    path('api/user/update/', update_learner_profile, name='api_update_user'),
    path('api/user/change-password/', reset_account_password, name='api_change_password'),
    # 找回密码两步走：先发验证码，再凭码重置
    path('api/auth/send-reset-code/', send_reset_code, name='api_send_reset_code'),
    path('api/auth/reset-password/', reset_forgotten_password, name='api_reset_password'),

    # 学习任务
    path('api/tasks/', fetch_learning_tasks, name='api_get_tasks'),
    path('api/tasks/add/', create_learning_task, name='api_add_task'),
    path('api/tasks/update/', refresh_learning_task, name='api_update_task'),
    path('api/tasks/delete/', remove_learning_task, name='api_delete_task'),

    # 学习伙伴
    path('api/partners/list/', fetch_partner_list, name='api_get_partners_list'),
    path('api/partners/detail/<int:partner_id>/', fetch_partner_detail, name='api_get_partner_detail'),
    path('api/partners/recommended/', recommend_study_buddies, name='api_get_recommended_partners'),
    path('api/partners/connect/', send_buddy_invite, name='api_connect_partner'),
    path('api/partners/pending/', fetch_pending_invites, name='api_get_pending_partner_requests'),
    path('api/partners/respond/', handle_buddy_invite, name='api_respond_partner_request'),
    path('api/partners/<int:partner_id>/delete/', jiesan_partner_link, name='api_delete_partner'),

    # 聊天
    path('api/chat/messages/<int:partner_id>/', fetch_chat_history, name='api_get_chat_messages'),
    path('api/chat/send/', send_chat_message, name='api_send_message'),
    path('api/chat/recent/', fetch_recent_conversations, name='api_get_recent_chats'),
    path('api/chat/mark-read/', mark_chat_read, name='api_mark_messages_read'),
    path('api/chat/ai-send/', ask_ai_assistant, name='api_send_ai_message'),
    # @AI 助理是否可用，前端按钮显隐用
    path('api/chat/ai-status/', ai_status, name='api_ai_status'),

    # 礼物与积分
    path('api/gift/send/', send_buddy_gift, name='api_send_gift'),

    # 学习统计与专注
    path('api/study/stats/', fetch_growth_stats, name='api_get_study_stats'),
    path('api/study/add-focus-time/', record_focus_minutes, name='api_add_focus_time'),

    # 话题（并进帖子广场：榜单/发起保留，详情与评论走帖子接口）
    path('api/topics/', fetch_topic_board, name='api_get_topics'),
    path('api/topics/create/', publish_topic, name='api_create_topic'),
    path('api/topics/pending/', fetch_pending_topics, name='api_get_pending_topics'),
    path('api/topics/approve/', approve_topic, name='api_approve_topic'),
    path('api/topics/reject/', reject_topic, name='api_reject_topic'),

    # 搭子评分
    path('api/score/update/', refresh_partner_score, name='api_update_partner_score'),

    # 学习小组
    path('api/groups/my/', fetch_my_groups, name='api_get_my_groups'),
    path('api/groups/detail/<int:group_id>/', fetch_group_detail, name='api_get_group_detail'),
    path('api/groups/create/', create_study_group, name='api_create_group'),
    path('api/groups/join/', join_group_by_code, name='api_join_group'),
    path('api/groups/apply/', apply_to_join_group, name='api_apply_group'),
    path('api/groups/leave/', leave_study_group, name='api_leave_group'),
    path('api/groups/<int:group_id>/messages/', fetch_group_chat, name='api_get_group_messages'),
    path('api/groups/send/', send_group_chat, name='api_send_group_message'),
    path('api/groups/handle-member/', manage_group_member, name='api_handle_group_member'),

    # 帖子广场
    path('api/posts/', fetch_post_feed, name='api_get_posts'),
    path('api/posts/create/', create_post, name='api_create_post'),
    path('api/posts/<int:post_id>/', fetch_post_detail, name='api_get_post_detail'),
    path('api/posts/<int:post_id>/comment/', create_post_comment, name='api_add_post_comment'),
    path('api/posts/<int:post_id>/like/', toggle_post_like, name='api_toggle_post_like'),
    path('api/posts/<int:post_id>/delete/', delete_post, name='api_delete_post'),

    # 举报与拉黑
    path('api/users/report/', report_user, name='api_report_user'),
    path('api/users/block/', block_user, name='api_block_user'),
    path('api/users/blocked/', fetch_blocked_users, name='api_get_blocked_users'),

    # 文件资源
    path('api/files/upload/', upload_resource, name='api_upload_file'),
    path('api/files/list/', fetch_my_resources, name='api_get_files'),
    path('api/files/shared/', fetch_public_resources, name='api_get_shared_files'),
    path('api/files/delete/<int:file_id>/', remove_resource, name='api_delete_file'),
    path('api/files/update/<int:file_id>/', update_resource_public, name='api_update_file_public'),
    path('api/files/send/', send_file_in_chat, name='api_send_file_message'),
    path('api/files/download/<int:file_id>/', download_resource, name='api_download_file'),

    # 通知
    path('api/notifications/', fetch_notification_inbox, name='api_get_notifications'),
    path('api/notifications/mark-read/', mark_notification_read, name='api_mark_notification_read'),
    path('api/notifications/clear/', clear_notification_inbox, name='api_clear_notifications'),

    # 意见反馈
    path('api/feedback/submit/', submit_feedback, name='api_feedback_submit'),

    # 管理看板（只读统计 + 审核与处理操作）
    path('api/admin/overview/', admin_overview, name='api_admin_overview'),
    path('api/admin/recent-users/', admin_recent_users, name='api_admin_recent_users'),
    path('api/admin/todos/', admin_todos, name='api_admin_todos'),
    path('api/admin/library-stats/', admin_library_stats, name='api_admin_library_stats'),
    # 举报处理：resolved=查实 / dismissed=驳回
    path('api/admin/process-report/', admin_process_report, name='api_admin_process_report'),
    # 用户管理：搜索、重置密码、封禁/解封
    path('api/admin/users/', admin_user_list, name='api_admin_users'),
    path('api/admin/reset-user-password/', admin_reset_user_password, name='api_admin_reset_user_password'),
    path('api/admin/toggle-user-disabled/', admin_toggle_user_disabled, name='api_admin_toggle_user_disabled'),
    # 帖子管理：列表、删除违规帖、置顶
    path('api/admin/posts/', admin_post_list, name='api_admin_posts'),
    path('api/admin/delete-post/', admin_delete_post, name='api_admin_delete_post'),
    path('api/admin/toggle-post-pinned/', admin_toggle_post_pinned, name='api_admin_toggle_post_pinned'),
    # AI助理接口配置：读取（打码）/保存
    path('api/admin/ai-config/', admin_get_ai_config, name='api_admin_ai_config'),
    path('api/admin/ai-config/save/', admin_save_ai_config, name='api_admin_save_ai_config'),
]
