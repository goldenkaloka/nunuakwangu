from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Store


@receiver(post_save, sender=Store)
def activate_store_trial(sender, instance, created, **kwargs):
    """
    Mara store mpya inapotengenezwa, anzisha trial ya wiki 2 moja kwa moja.
    Stores zilizopo hazibadiliki — zinabaki na muda wa bure mpaka admin aziweke.
    """
    if created and not instance.trial_ends_at:
        instance.activate_trial()
