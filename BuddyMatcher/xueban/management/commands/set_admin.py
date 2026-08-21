"""把指定手机号的账号提升或降级为管理员。

用法：
    python manage.py set_admin 13800000001          # 提升为管理员
    python manage.py set_admin 13800000001 --revoke # 降回普通用户

演示环境一般这么用：先用 seed_demo 造好数据，再把某个账号提成管理员，
用这个账号登录管理看板截图。没有这个命令就得手写 SQL，太别扭。
"""

from django.core.management.base import BaseCommand, CommandError

from xueban.models import User


class Command(BaseCommand):
    help = '设置或取消指定手机号账号的管理员角色'

    def add_arguments(self, parser):
        parser.add_argument('phone', type=str, help='目标账号的手机号')
        parser.add_argument('--revoke', action='store_true', help='降级为普通用户（默认是提升）')

    def handle(self, *args, **options):
        phone = options['phone']
        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            raise CommandError(f'手机号 {phone} 对应的账号不存在')

        if options['revoke']:
            user.role = 'normal'
            user.save(update_fields=['role'])
            self.stdout.write(self.style.SUCCESS(f'{user.nickname}（{phone}）已降级为普通用户'))
        else:
            user.role = 'admin'
            user.save(update_fields=['role'])
            self.stdout.write(self.style.SUCCESS(f'{user.nickname}（{phone}）已提升为管理员'))
