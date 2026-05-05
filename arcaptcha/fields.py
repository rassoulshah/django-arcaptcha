from rest_framework import serializers

from .validators import ArcaptchaValidator


class ArcaptchaField(serializers.CharField):
    """
    Drop-in write-only DRF CharField that validates the Arcaptcha token.

    Delegates entirely to ArcaptchaValidator — no policy lives here.
    The validator is appended to self.validators after super().__init__()
    so any user-supplied validators are preserved.

        captcha = ArcaptchaField()
        captcha = ArcaptchaField(required=False)  # optional
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("write_only", True)
        super().__init__(**kwargs)
        self.validators.append(ArcaptchaValidator())


class ArcaptchaMixin:
    """
    Injects ArcaptchaField into any serializer without an explicit declaration.

        class LoginSerializer(ArcaptchaMixin, serializers.Serializer):
            email    = serializers.EmailField()
            password = serializers.CharField()
            # `captcha` injected automatically ↑

    Class attributes
    ----------------
    CAPTCHA_FIELD_NAME : str   Name of the POST key (default: "captcha")
    CAPTCHA_REQUIRED   : bool  Whether the field is required (default: True)
    """

    CAPTCHA_FIELD_NAME: str = "captcha"
    CAPTCHA_REQUIRED: bool = True

    def get_fields(self):
        fields = super().get_fields()  # type: ignore[misc]
        name = self.CAPTCHA_FIELD_NAME
        if name not in fields:
            fields[name] = ArcaptchaField(required=self.CAPTCHA_REQUIRED)
        return fields
