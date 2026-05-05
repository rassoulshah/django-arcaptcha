from django.apps import AppConfig


class ArcaptchaConfig(AppConfig):
    name = "arcaptcha"
    verbose_name = "Arcaptcha"

    def ready(self):
        from . import checks
