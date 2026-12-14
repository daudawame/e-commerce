from django.apps import AppConfig


class LearningConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'learning'
    verbose_name = 'Learning Centre'

    def ready(self):
        # Importing the module registers the booking/session notice receivers.
        from . import signals  # noqa: F401
