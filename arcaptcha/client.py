from arcaptcha_python import Arcaptcha

from .conf import conf


class ArcaptchaServiceError(Exception):
    """Raised when the Arcaptcha API is unreachable or returns an unexpected error."""


def verify_arcaptcha(token: str) -> bool:
    """
    Call the Arcaptcha API and return True if the token is valid, False otherwise.
    Raises ArcaptchaServiceError on network or service failure.

    This function is a thin HTTP wrapper — it has no knowledge of
    ARCAPTCHA_DISABLE or any other environment policy.
    """
    try:
        return Arcaptcha.Captcha(
            site_key=conf.SITE_KEY,
            secret_key=conf.SECRET_KEY,
        ).verify(response=token)
    except Exception as exc:
        raise ArcaptchaServiceError() from exc
