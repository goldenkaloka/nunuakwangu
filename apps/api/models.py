import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


class ApiToken(models.Model):
    """Bearer token ya app ya muuzaji (Flutter)."""

    key = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_tokens',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    @classmethod
    def issue(cls, user):
        token = cls.objects.create(key=secrets.token_hex(32), user=user)
        stale = cls.objects.filter(user=user).order_by('-created_at')[5:]
        if stale:
            cls.objects.filter(pk__in=[t.pk for t in stale]).delete()
        return token

    def touch(self):
        now = timezone.now()
        if not self.last_used_at or (now - self.last_used_at).total_seconds() > 60:
            self.last_used_at = now
            self.save(update_fields=['last_used_at'])

    def __str__(self):
        return f"Token ya {self.user.username}"