"""视图包：按业务域拆成独立模块，这里统一导出，路由层只跟这个包打交道。

老版本是一个 3000 多行的单文件 views.py，后来实在维护不动了，
拆成了 auth/profile/task/partner/chat/group/topic/resource 等模块，
每个模块只管自己那摊事，找 bug 的时候按名字定位就行。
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
)

from .auth import (
    authenticate_account,
    create_learner_account,
    reset_account_password,
    destroy_session,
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
    disband_partner_link,
    refresh_partner_score,
)
from .chat import (
    fetch_chat_history,
    send_chat_message,
    fetch_recent_conversations,
    mark_chat_read,
)
from .ai_chat import ask_ai_assistant
from .study import fetch_growth_stats, record_focus_minutes
from .topics import (
    fetch_topic_board,
    fetch_topic_detail,
    post_topic_comment,
    publish_topic,
    fetch_pending_topics,
    approve_topic,
    reject_topic,
)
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
from .posts import fetch_post_feed
from .resources import (
    upload_resource,
    fetch_my_resources,
    fetch_public_resources,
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
