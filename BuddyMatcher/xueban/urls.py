"""学伴应用路由。

URL 路径从第一个版本就没动过，前端 api.js 和页面模板都按这套路径调，
所以重构时只换了函数名和模块归属，路径保持原样。
"""

from django.urls import path

from .views.pages import (
    index, dashboard, find_partner, study_partner, my_group, post_square,
    growth_track, resource_station, settings_view, resource_explore,
    login_view, register_step1, register_step2, register_step3,
    help_guide, help_faq, help_feedback,
)
from .views.auth import (
    authenticate_account, create_learner_account, destroy_session,
    reset_account_password,
)
from .views.profile import fetch_learner_profile, update_learner_profile
from .views.tasks import (
    fetch_learning_tasks, create_learning_task, refresh_learning_task,
    remove_learning_task,
)
from .views.partners import (
    fetch_partner_list, fetch_partner_detail, recommend_study_buddies,
    send_buddy_invite, fetch_pending_invites, handle_buddy_invite,
    disband_partner_link, refresh_partner_score,
)
from .views.chat import (
    fetch_chat_history, send_chat_message, fetch_recent_conversations,
    mark_chat_read,
)
from .views.ai_chat import ask_ai_assistant
from .views.study import fetch_growth_stats, record_focus_minutes
from .views.topics import (
    fetch_topic_board, fetch_topic_detail, post_topic_comment,
    publish_topic, fetch_pending_topics, approve_topic, reject_topic,
)
from .views.groups import (
    fetch_my_groups, fetch_group_detail, create_study_group,
    join_group_by_code, apply_to_join_group, leave_study_group,
    fetch_group_chat, send_group_chat, manage_group_member,
)
from .views.posts import fetch_post_feed
from .views.resources import (
    upload_resource, fetch_my_resources, fetch_public_resources,
    remove_resource, send_file_in_chat, download_resource,
)
from .views.gifts import send_buddy_gift
from .views.notifications import (
    fetch_notification_inbox, mark_notification_read, clear_notification_inbox,
)
from .views.feedback import submit_feedback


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

    # 用户认证
    path('api/login/', authenticate_account, name='api_login'),
    path('api/register/', create_learner_account, name='api_register'),
    path('api/logout/', destroy_session, name='api_logout'),
    path('api/user/info/', fetch_learner_profile, name='api_get_user_info'),
    path('api/user/update/', update_learner_profile, name='api_update_user'),
    path('api/user/change-password/', reset_account_password, name='api_change_password'),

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
    path('api/partners/<int:partner_id>/delete/', disband_partner_link, name='api_delete_partner'),

    # 聊天
    path('api/chat/messages/<int:partner_id>/', fetch_chat_history, name='api_get_chat_messages'),
    path('api/chat/send/', send_chat_message, name='api_send_message'),
    path('api/chat/recent/', fetch_recent_conversations, name='api_get_recent_chats'),
    path('api/chat/mark-read/', mark_chat_read, name='api_mark_messages_read'),
    path('api/chat/ai-send/', ask_ai_assistant, name='api_send_ai_message'),

    # 礼物与积分
    path('api/gift/send/', send_buddy_gift, name='api_send_gift'),

    # 学习统计与专注
    path('api/study/stats/', fetch_growth_stats, name='api_get_study_stats'),
    path('api/study/add-focus-time/', record_focus_minutes, name='api_add_focus_time'),

    # 话题
    path('api/topics/', fetch_topic_board, name='api_get_topics'),
    path('api/topics/detail/<int:topic_id>/', fetch_topic_detail, name='api_get_topic_detail'),
    path('api/topics/<int:topic_id>/comment/', post_topic_comment, name='api_add_topic_comment'),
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

    # 文件资源
    path('api/files/upload/', upload_resource, name='api_upload_file'),
    path('api/files/list/', fetch_my_resources, name='api_get_files'),
    path('api/files/shared/', fetch_public_resources, name='api_get_shared_files'),
    path('api/files/delete/<int:file_id>/', remove_resource, name='api_delete_file'),
    path('api/files/send/', send_file_in_chat, name='api_send_file_message'),
    path('api/files/download/<int:file_id>/', download_resource, name='api_download_file'),

    # 通知
    path('api/notifications/', fetch_notification_inbox, name='api_get_notifications'),
    path('api/notifications/mark-read/', mark_notification_read, name='api_mark_notification_read'),
    path('api/notifications/clear/', clear_notification_inbox, name='api_clear_notifications'),

    # 意见反馈
    path('api/feedback/submit/', submit_feedback, name='api_feedback_submit'),
]
