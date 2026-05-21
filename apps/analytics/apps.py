from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.analytics'

    from django.apps import AppConfig

    def ready(self):
        import apps.analytics.handlers 
