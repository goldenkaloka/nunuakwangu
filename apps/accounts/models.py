from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    phone_number = models.CharField(max_length=20, blank=True, null=True, help_text="Mfano: 0712345678 au +255712345678")
    is_seller = models.BooleanField(default=True, help_text="Inamtambulisha kama muuzaji kwenye mfumo")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.username} ({self.get_full_name() or 'Muuzaji'})"
