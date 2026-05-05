# Minimal Django settings for running the test suite.
# This file is only used during development of the library itself.
# End-users of the library use their own project's settings.

SECRET_KEY = "test-secret-key-not-for-production"

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "arcaptcha",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME":   ":memory:",
    }
}

# Disable real API calls during tests.
# Individual tests override this where needed.
ARCAPTCHA_SITE_KEY   = "test_site_key"
ARCAPTCHA_SECRET_KEY = "test_secret_key"
ARCAPTCHA_DISABLE    = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
