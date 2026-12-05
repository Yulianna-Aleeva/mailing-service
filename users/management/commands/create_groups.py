from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Создаёт группу Менеджер с правами согласно ТЗ'

    def handle(self, *args, **options):
        manager_group, _ = Group.objects.get_or_create(name='Менеджер')
        permissions = Permission.objects.filter(
            codename__in=[
                'can_view_all_mailings',
                'can_disable_mailing',
                'can_view_all_users',
                'can_block_user',
                'view_client',
                'view_mailing',
            ]
        )
        manager_group.permissions.set(permissions)
        self.stdout.write(self.style.SUCCESS('Группа «Менеджер» успешно настроена.'))
