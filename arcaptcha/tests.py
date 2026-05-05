"""
arcaptcha/tests.py
------------------
Run with:
    python manage.py test arcaptcha
    pytest arcaptcha/tests.py -v

Patching strategy
-----------------
conf.py is now a lazy proxy (_Conf) that reads django.conf.settings on every
attribute access, so @override_settings works everywhere without any manual
module reloading or attribute patching on conf.
"""
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from arcaptcha.client import ArcaptchaServiceError, verify_arcaptcha
from arcaptcha.fields import ArcaptchaField, ArcaptchaMixin
from arcaptcha.validators import ArcaptchaValidator

_LIB = "arcaptcha.client.Arcaptcha.Captcha"


# ═══════════════════════════════════════════════════════════════════════════
# checks.py
# ═══════════════════════════════════════════════════════════════════════════

class TestSystemChecks(TestCase):

    def _run(self, **overrides):
        from arcaptcha.checks import arcaptcha_system_check
        with override_settings(**overrides):
            return arcaptcha_system_check(None)

    def test_W001_when_disabled(self):
        results = self._run(ARCAPTCHA_DISABLE=True)
        self.assertIn("arcaptcha.W001", [r.id for r in results])

    def test_no_key_errors_when_disabled(self):
        results = self._run(
            ARCAPTCHA_DISABLE=True,
            ARCAPTCHA_SITE_KEY="",
            ARCAPTCHA_SECRET_KEY="",
        )
        ids = [r.id for r in results]
        self.assertNotIn("arcaptcha.E001", ids)
        self.assertNotIn("arcaptcha.E002", ids)

    def test_E001_missing_site_key(self):
        results = self._run(
            ARCAPTCHA_DISABLE=False,
            ARCAPTCHA_SITE_KEY="",
            ARCAPTCHA_SECRET_KEY="sec",
        )
        self.assertIn("arcaptcha.E001", [r.id for r in results])

    def test_E002_missing_secret_key(self):
        results = self._run(
            ARCAPTCHA_DISABLE=False,
            ARCAPTCHA_SITE_KEY="key",
            ARCAPTCHA_SECRET_KEY="",
        )
        self.assertIn("arcaptcha.E002", [r.id for r in results])

    def test_no_errors_with_valid_settings(self):
        results = self._run(
            ARCAPTCHA_DISABLE=False,
            ARCAPTCHA_SITE_KEY="key",
            ARCAPTCHA_SECRET_KEY="sec",
        )
        self.assertEqual(results, [])

    def test_registered_under_security_tag(self):
        from django.core.checks import Tags, registry
        checks = registry.get_checks(include_deployment_checks=True)
        names = [c.__name__ for c in checks if Tags.security in getattr(c, "tags", set())]
        self.assertIn("arcaptcha_system_check", names)


# ═══════════════════════════════════════════════════════════════════════════
# client.py
# ═══════════════════════════════════════════════════════════════════════════

class TestClient(TestCase):

    @patch(_LIB)
    def test_valid_token_returns_true(self, mock_class):
        mock_class.return_value.verify.return_value = True
        self.assertTrue(verify_arcaptcha("good_token"))

    @patch(_LIB)
    def test_invalid_token_returns_false(self, mock_class):
        mock_class.return_value.verify.return_value = False
        self.assertFalse(verify_arcaptcha("bad_token"))

    @patch(_LIB)
    def test_network_error_raises_ArcaptchaServiceError(self, mock_class):
        mock_class.return_value.verify.side_effect = Exception("timeout")
        with self.assertRaises(ArcaptchaServiceError):
            verify_arcaptcha("tok")

    @override_settings(ARCAPTCHA_SITE_KEY="my_site", ARCAPTCHA_SECRET_KEY="my_secret")
    @patch(_LIB)
    def test_built_with_correct_keys(self, mock_class):
        mock_class.return_value.verify.return_value = True
        verify_arcaptcha("tok")
        mock_class.assert_called_once_with(
            site_key="my_site",
            secret_key="my_secret",
        )

    @override_settings(ARCAPTCHA_DISABLE=True)
    @patch(_LIB)
    def test_client_does_not_check_disable(self, mock_class):
        """client.py must not know about DISABLE — that is validator's concern."""
        mock_class.return_value.verify.return_value = True
        verify_arcaptcha("tok")
        mock_class.assert_called_once()


# ═══════════════════════════════════════════════════════════════════════════
# validators.py
# ═══════════════════════════════════════════════════════════════════════════

class TestArcaptchaValidator(TestCase):

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=True)
    def test_valid_token_passes(self, _):
        ArcaptchaValidator()("good_token")  # must not raise

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=False)
    def test_invalid_token_raises_with_correct_code(self, _):
        with self.assertRaises(ValidationError) as ctx:
            ArcaptchaValidator()("bad_token")
        self.assertEqual(ctx.exception.detail[0].code, "captcha_invalid")

    @patch("arcaptcha.validators.verify_arcaptcha", side_effect=ArcaptchaServiceError)
    def test_service_error_raises_with_correct_code(self, _):
        with self.assertRaises(ValidationError) as ctx:
            ArcaptchaValidator()("tok")
        self.assertEqual(ctx.exception.detail[0].code, "captcha_error")

    @patch("arcaptcha.validators.verify_arcaptcha", side_effect=ArcaptchaServiceError)
    def test_service_error_is_logged(self, _):
        with self.assertLogs("arcaptcha.validators", level="ERROR"):
            with self.assertRaises(ValidationError):
                ArcaptchaValidator()("tok")

    @override_settings(ARCAPTCHA_DISABLE=True)
    @patch("arcaptcha.validators.verify_arcaptcha")
    def test_disable_skips_api_call(self, mock_verify):
        ArcaptchaValidator()("any")
        mock_verify.assert_not_called()

    def test_invalid_and_error_messages_are_distinct(self):
        self.assertNotEqual(
            ArcaptchaValidator.messages["captcha_invalid"],
            ArcaptchaValidator.messages["captcha_error"],
        )

    def test_repr(self):
        self.assertEqual(repr(ArcaptchaValidator()), "ArcaptchaValidator()")


# ═══════════════════════════════════════════════════════════════════════════
# fields.py — ArcaptchaField
# ═══════════════════════════════════════════════════════════════════════════

class _SimpleSerializer(serializers.Serializer):
    captcha = ArcaptchaField()


class TestArcaptchaField(TestCase):

    def test_write_only_by_default(self):
        self.assertTrue(ArcaptchaField().write_only)

    def test_required_by_default(self):
        self.assertTrue(ArcaptchaField().required)

    def test_can_be_optional(self):
        self.assertFalse(ArcaptchaField(required=False).required)

    def test_validator_appended(self):
        self.assertTrue(
            any(isinstance(v, ArcaptchaValidator) for v in ArcaptchaField().validators)
        )

    def test_user_supplied_validators_preserved(self):
        custom = lambda v: None  # noqa: E731
        field = ArcaptchaField(validators=[custom])
        validator_types = [v for v in field.validators if v is custom]
        self.assertTrue(validator_types, "User-supplied validator was dropped")

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=True)
    def test_valid_token_passes(self, _):
        s = _SimpleSerializer(data={"captcha": "tok"})
        self.assertTrue(s.is_valid(), s.errors)

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=False)
    def test_invalid_token_under_field_key(self, _):
        s = _SimpleSerializer(data={"captcha": "bad"})
        self.assertFalse(s.is_valid())
        self.assertIn("captcha", s.errors)

    @patch("arcaptcha.validators.verify_arcaptcha", side_effect=ArcaptchaServiceError)
    def test_service_error_under_field_key(self, _):
        s = _SimpleSerializer(data={"captcha": "tok"})
        self.assertFalse(s.is_valid())
        self.assertIn("captcha", s.errors)

    def test_missing_field_fails(self):
        s = _SimpleSerializer(data={})
        self.assertFalse(s.is_valid())
        self.assertIn("captcha", s.errors)

    def test_blank_field_fails(self):
        s = _SimpleSerializer(data={"captcha": ""})
        self.assertFalse(s.is_valid())
        self.assertIn("captcha", s.errors)


# ═══════════════════════════════════════════════════════════════════════════
# fields.py — ArcaptchaMixin
# ═══════════════════════════════════════════════════════════════════════════

class TestArcaptchaMixin(TestCase):

    def test_injects_captcha_field(self):
        class S(ArcaptchaMixin, serializers.Serializer):
            email = serializers.EmailField()

        self.assertIsInstance(S().get_fields()["captcha"], ArcaptchaField)

    def test_does_not_override_explicit_field(self):
        class S(ArcaptchaMixin, serializers.Serializer):
            captcha = ArcaptchaField(required=False)

        self.assertFalse(S().get_fields()["captcha"].required)

    def test_custom_field_name(self):
        class S(ArcaptchaMixin, serializers.Serializer):
            CAPTCHA_FIELD_NAME = "token"

        fields = S().get_fields()
        self.assertIn("token", fields)
        self.assertNotIn("captcha", fields)

    def test_captcha_required_false(self):
        class S(ArcaptchaMixin, serializers.Serializer):
            CAPTCHA_REQUIRED = False

        self.assertFalse(S().get_fields()["captcha"].required)

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=True)
    def test_end_to_end_valid(self, _):
        class S(ArcaptchaMixin, serializers.Serializer):
            email = serializers.EmailField()

        s = S(data={"email": "a@b.com", "captcha": "tok"})
        self.assertTrue(s.is_valid(), s.errors)

    @patch("arcaptcha.validators.verify_arcaptcha", return_value=False)
    def test_end_to_end_invalid(self, _):
        class S(ArcaptchaMixin, serializers.Serializer):
            email = serializers.EmailField()

        s = S(data={"email": "a@b.com", "captcha": "bad"})
        self.assertFalse(s.is_valid())
        self.assertIn("captcha", s.errors)
