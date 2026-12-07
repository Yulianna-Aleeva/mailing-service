from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils import timezone
from .models import Mailing, MailingAttempt


def send_mailing(mailing: Mailing) -> tuple[bool, str]:
    mailing.update_status()

    if not mailing.is_active:
        return False, 'Рассылка отключена менеджером.'

    now = timezone.now()
    if not (mailing.start_time <= now <= mailing.end_time):
        return False, 'Отправка невозможна: текущее время вне периода действия рассылки.'

    recipients = mailing.recipients.all()
    if not recipients.exists():
        return False, 'В рассылке не указаны получатели.'

    from_email = settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER
    attempts = []
    success_count = 0
    error_count = 0

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=from_email,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            attempts.append(
                MailingAttempt(
                    mailing=mailing,
                    status=MailingAttempt.SUCCESS,
                    server_response=f'{recipient.email}: Письмо успешно отправлено',
                )
            )
            success_count += 1
        except Exception as e:
            attempts.append(
                MailingAttempt(
                    mailing=mailing,
                    status=MailingAttempt.FAILED,
                    server_response=f'{recipient.email}: {e}',
                )
            )
            error_count += 1

    MailingAttempt.objects.bulk_create(attempts)
    return True, f'Рассылка выполнена. Успешно: {success_count}, ошибок: {error_count}.'


def get_cached_mailings():
    key = 'all_mailings_list'
    mailings = cache.get(key)
    if mailings is None:
        mailings = list(
            Mailing.objects.select_related('message', 'owner')
            .prefetch_related('recipients')
            .order_by('-start_time')
        )
        cache.set(key, mailings, 60 * 5)
    return mailings
