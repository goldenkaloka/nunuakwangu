from django.apps import AppConfig


class FeedConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.feed'
    verbose_name = 'Social Commerce Feed'

    def ready(self):
        from . import signals  # noqa: F401
