from django.core.management.base import BaseCommand
from django.utils import timezone
from mailings.models import Mailing
from mailings.services import send_mailing


class Command(BaseCommand):
    help = 'Запуск всех активных рассылок, попадающих в текущий интервал времени'

    def handle(self, *args, **options):
        now = timezone.now()
        mailings = (
            Mailing.objects.select_related('message')
            .prefetch_related('recipients')
            .filter(
                is_active=True,
                start_time__lte=now,
                end_time__gte=now,
            )
        )

        if not mailings.exists():
            self.stdout.write(self.style.WARNING('Нет активных рассылок для отправки.'))
            return

        for mailing in mailings:
            success, message = send_mailing(mailing)
            style = self.style.SUCCESS if success else self.style.ERROR
            self.stdout.write(style(f'Рассылка #{mailing.pk}: {message}'))
