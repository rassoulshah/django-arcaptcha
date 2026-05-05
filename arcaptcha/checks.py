from django.core.checks import Error, Tags, Warning, register

from .conf import conf


@register(Tags.security)
def arcaptcha_system_check(app_configs, **kwargs):
    """
    Validates Arcaptcha settings at startup and during `manage.py check --deploy`.
    Registered under Tags.security so CI/CD deployment checks include it.
    """
    if conf.DISABLE:
        return [Warning(
            "Arcaptcha verification is DISABLED.",
            hint="Ensure ARCAPTCHA_DISABLE is not set in production.",
            id="arcaptcha.W001",
        )]

    errors = []

    if not conf.SITE_KEY:
        errors.append(Error(
            "ARCAPTCHA_SITE_KEY is not set.",
            hint=(
                "Add ARCAPTCHA_SITE_KEY = 'your_site_key' to settings.py. "
                "Get your keys at https://arcaptcha.ir"
            ),
            id="arcaptcha.E001",
        ))

    if not conf.SECRET_KEY:
        errors.append(Error(
            "ARCAPTCHA_SECRET_KEY is not set.",
            hint=(
                "Add ARCAPTCHA_SECRET_KEY = 'your_secret_key' to settings.py. "
                "Get your keys at https://arcaptcha.ir"
            ),
            id="arcaptcha.E002",
        ))

    return errors
