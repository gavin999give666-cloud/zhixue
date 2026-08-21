"""视图包：按业务域拆成独立模块，这里统一导出，路由层只跟这个包打交道。

老版本是一个 3000 多行的单文件 views.py，后来实在维护不动了，
拆成了 auth/profile/task/partner/chat/group/post/resource 等模块，
每个模块只管自己那摊事，找 bug 的时候按名字定位就行。
话题广场并进帖子广场之后 topics 模块就撤了，逻辑收在 post_square 里。
"""

from .pages import (
    index,
    dashboard,
    find_partner,
    study_partner,
    my_group,
    post_square,
    growth_track,
    resource_station,
    settings_view,
    resource_explore,
    login_view,
    register_step1,
    register_step2,
    register_step3,
    help_guide,
    help_faq,
    help_feedback,
    help_about,
    help_contact,
    help_privacy,
    help_terms,
    chat_view,
    admin_dashboard,
)

from .auth import (
    authenticate_account,
    create_learner_account,
    destroy_session,
    reset_account_password,
    send_reset_code,
    reset_forgotten_password,
)

from .profile import fetch_learner_profile, update_learner_profile
from .tasks import (
    fetch_learning_tasks,
    create_learning_task,
    refresh_learning_task,
    remove_learning_task,
)
from .partners import (
    fetch_partner_list,
    fetch_partner_detail,
    recommend_study_buddies,
    send_buddy_invite,
    fetch_pending_invites,
    handle_buddy_invite,
    jiesan_partner_link,
    refresh_partner_score,
)
from .chat import (
    fetch_chat_history,
    send_chat_message,
    fetch_recent_conversations,
    mark_chat_read,
)
from .ai_chat import ask_ai_assistant, ai_status, admin_get_ai_config, admin_save_ai_config
from .study import fetch_growth_stats, record_focus_minutes
from .groups import (
    fetch_my_groups,
    fetch_group_detail,
    create_study_group,
    join_group_by_code,
    apply_to_join_group,
    leave_study_group,
    fetch_group_chat,
    send_group_chat,
    manage_group_member,
)
from .post_square import (
    fetch_post_feed,
    create_post,
    fetch_post_detail,
    create_post_comment,
    toggle_post_like,
    delete_post,
    fetch_topic_board,
    publish_topic,
    fetch_pending_topics,
    approve_topic,
    reject_topic,
)
from .reports import report_user, block_user, fetch_blocked_users
from .resources import (
    upload_resource,
    fetch_my_resources,
    fetch_public_resources,
    update_resource_public,
    remove_resource,
    send_file_in_chat,
    download_resource,
)
from .gifts import send_buddy_gift
from .notifications import (
    fetch_notification_inbox,
    mark_notification_read,
    clear_notification_inbox,
)
from .feedback import submit_feedback
from .admin_api import (
    admin_overview,
    admin_recent_users,
    admin_todos,
    admin_library_stats,
    admin_process_report,
    admin_user_list,
    admin_reset_user_password,
    admin_toggle_user_disabled,
    admin_post_list,
    admin_delete_post,
    admin_toggle_post_pinned,
)