from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from .models import Client, Mailing


@receiver([post_save, post_delete], sender=Mailing)
@receiver([post_save, post_delete], sender=Client)
def clear_mailings_cache(sender, **kwargs):
    cache.delete('all_mailings_list')
