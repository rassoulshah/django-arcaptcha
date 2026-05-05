from django.conf import settings as django_settings


def _get(name: str, default=None):
    """Read from django.conf.settings at call time, not import time.
    This makes @override_settings work correctly in tests."""
    return getattr(django_settings, name, default)


class _Conf:
    """Lazy proxy — every attribute read hits django.conf.settings live."""

    @property
    def SITE_KEY(self) -> str:
        return _get("ARCAPTCHA_SITE_KEY", "")

    @property
    def SECRET_KEY(self) -> str:
        return _get("ARCAPTCHA_SECRET_KEY", "")

    @property
    def DISABLE(self) -> bool:
        return bool(_get("ARCAPTCHA_DISABLE", False))

    @property
    def LANG(self) -> str:
        return _get("ARCAPTCHA_LANG", "en")

    @property
    def THEME(self) -> str:
        return _get("ARCAPTCHA_THEME", "light")

    @property
    def SIZE(self) -> str:
        return _get("ARCAPTCHA_SIZE", "normal")


conf = _Conf()
