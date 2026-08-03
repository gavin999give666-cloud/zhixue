from django.contrib import admin
from .models import User, ChatMessage, Task, StudyPartner, StudyStat, Topic, Group, GroupMember, GroupMessage

admin.site.register(User)
admin.site.register(ChatMessage)
admin.site.register(Task)
admin.site.register(StudyPartner)
admin.site.register(StudyStat)
admin.site.register(Topic)
admin.site.register(Group)
admin.site.register(GroupMember)
admin.site.register(GroupMessage)