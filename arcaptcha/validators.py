import logging

from rest_framework.exceptions import ValidationError

from .client import ArcaptchaServiceError, verify_arcaptcha
from .conf import conf

logger = logging.getLogger(__name__)


class ArcaptchaValidator:
    """
    DRF-compatible callable validator.

    Owns all validation policy:
      - ARCAPTCHA_DISABLE bypass for test / local environments
      - Calling verify_arcaptcha (the thin HTTP client)
      - Raising DRF ValidationError with distinct codes and user-safe messages
      - Logging service errors server-side without leaking details to the client

    Usage
    -----
    # Attached to a DRF field
    captcha = serializers.CharField(validators=[ArcaptchaValidator()])

    # Called directly in a view or Celery task
    ArcaptchaValidator()(request.data["captcha"])
    """

    messages = {
        "captcha_invalid": "Invalid or expired captcha. Please try again.",
        "captcha_error": "Captcha verification is temporarily unavailable. Please try again later.",
    }

    def __call__(self, value: str) -> None:
        if conf.DISABLE:
            return

        try:
            is_valid = verify_arcaptcha(value)
        except ArcaptchaServiceError as exc:
            logger.exception("Arcaptcha service error: %s", exc)
            raise ValidationError(self.messages["captcha_error"], code="captcha_error")

        if not is_valid:
            raise ValidationError(self.messages["captcha_invalid"], code="captcha_invalid")

    def __repr__(self) -> str:
        return "ArcaptchaValidator()"
