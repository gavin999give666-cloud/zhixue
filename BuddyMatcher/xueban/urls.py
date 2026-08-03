from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('find-partner/', views.find_partner, name='find_partner'),
    path('study-partner/', views.study_partner, name='study_partner'),
    path('my-group/', views.my_group, name='my_group'),
    path('post-square/', views.post_square, name='post_square'),
    path('growth-track/', views.growth_track, name='growth_track'),
    path('resource-station/', views.resource_station, name='resource_station'),
    path('settings/', views.settings_view, name='settings'),
    path('resource-explore/', views.resource_explore, name='resource_explore'),
    path('login/', views.login_view, name='login_view'),
    path('register/step1/', views.register_step1, name='register_step1'),
    path('register/step2/', views.register_step2, name='register_step2'),
    path('register/step3/', views.register_step3, name='register_step3'),
    
    
    path('help/guide/', views.help_guide, name='help_guide'),
    path('help/faq/', views.help_faq, name='help_faq'),
    path('help/feedback/', views.help_feedback, name='help_feedback'),

    
    path('api/login/', views.api_login, name='api_login'),
    path('api/register/', views.api_register, name='api_register'),
    path('api/logout/', views.api_logout, name='api_logout'),

    
    path('api/user/info/', views.api_get_user_info, name='api_get_user_info'),
    path('api/user/update/', views.api_update_user, name='api_update_user'),
    path('api/user/change-password/', views.api_change_password, name='api_change_password'),

    
    path('api/tasks/', views.api_get_tasks, name='api_get_tasks'),
    path('api/tasks/add/', views.api_add_task, name='api_add_task'),
    path('api/tasks/update/', views.api_update_task, name='api_update_task'),
    path('api/tasks/delete/', views.api_delete_task, name='api_delete_task'),

    
    path('api/partners/list/', views.api_get_partners_list, name='api_get_partners_list'),
    path('api/partners/detail/<int:partner_id>/', views.api_get_partner_detail, name='api_get_partner_detail'),
    path('api/partners/recommended/', views.api_get_recommended_partners, name='api_get_recommended_partners'),
    path('api/partners/connect/', views.api_connect_partner, name='api_connect_partner'),
    path('api/partners/pending/', views.api_get_pending_partner_requests, name='api_get_pending_partner_requests'),
    path('api/partners/respond/', views.api_respond_partner_request, name='api_respond_partner_request'),
    path('api/partners/<int:partner_id>/delete/', views.api_delete_partner, name='api_delete_partner'),

    
    path('api/chat/messages/<int:partner_id>/', views.api_get_chat_messages, name='api_get_chat_messages'),
    path('api/chat/send/', views.api_send_message, name='api_send_message'),
    path('api/chat/recent/', views.api_get_recent_chats, name='api_get_recent_chats'),
    path('api/chat/mark-read/', views.api_mark_messages_read, name='api_mark_messages_read'),
    path('api/chat/ai-send/', views.api_send_ai_message, name='api_send_ai_message'),

    
    path('api/gift/send/', views.api_send_gift, name='api_send_gift'),

    
    path('api/study/stats/', views.api_get_study_stats, name='api_get_study_stats'),
    path('api/study/add-focus-time/', views.api_add_focus_time, name='api_add_focus_time'),

    
    path('api/topics/', views.api_get_topics, name='api_get_topics'),
    path('api/topics/detail/<int:topic_id>/', views.api_get_topic_detail, name='api_get_topic_detail'),
    path('api/topics/<int:topic_id>/comment/', views.api_add_topic_comment, name='api_add_topic_comment'),
    path('api/topics/create/', views.api_create_topic, name='api_create_topic'),
    path('api/topics/pending/', views.api_get_pending_topics, name='api_get_pending_topics'),
    path('api/topics/approve/', views.api_approve_topic, name='api_approve_topic'),
    path('api/topics/reject/', views.api_reject_topic, name='api_reject_topic'),

    
    path('api/score/update/', views.api_update_partner_score, name='api_update_partner_score'),

    
    path('api/groups/my/', views.api_get_my_groups, name='api_get_my_groups'),
    path('api/groups/detail/<int:group_id>/', views.api_get_group_detail, name='api_get_group_detail'),
    path('api/groups/create/', views.api_create_group, name='api_create_group'),
    path('api/groups/join/', views.api_join_group, name='api_join_group'),
    path('api/groups/apply/', views.api_apply_group, name='api_apply_group'),
    path('api/groups/leave/', views.api_leave_group, name='api_leave_group'),
    path('api/groups/<int:group_id>/messages/', views.api_get_group_messages, name='api_get_group_messages'),
    path('api/groups/send/', views.api_send_group_message, name='api_send_group_message'),
    path('api/groups/handle-member/', views.api_handle_group_member, name='api_handle_group_member'),
    
    
    path('api/posts/', views.api_get_posts, name='api_get_posts'),

    
    path('api/files/upload/', views.api_upload_file, name='api_upload_file'),
    path('api/files/list/', views.api_get_files, name='api_get_files'),
    path('api/files/shared/', views.api_get_shared_files, name='api_get_shared_files'),
    path('api/files/delete/<int:file_id>/', views.api_delete_file, name='api_delete_file'),
    path('api/files/send/', views.api_send_file_message, name='api_send_file_message'),
    path('api/files/download/<int:file_id>/', views.api_download_file, name='api_download_file'),

    
    path('api/notifications/', views.api_get_notifications, name='api_get_notifications'),
    path('api/notifications/mark-read/', views.api_mark_notification_read, name='api_mark_notification_read'),
    path('api/notifications/clear/', views.api_clear_notifications, name='api_clear_notifications'),
]