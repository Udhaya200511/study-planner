from django.apps import AppConfig
from django.db.models.signals import post_save


class PlannerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'planner'

    def ready(self):
        # Import signals
        from . import signals
