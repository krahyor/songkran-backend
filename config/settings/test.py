import os

from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F403

SECRET_KEY = get_random_secret_key()
EXPOSE_API_DOCS = True
ALLOWED_HOSTS = ["testserver", "localhost"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

# Opt in to the development PostgreSQL server using Django's separate test database.
if os.environ.get("SONGKRAN_TEST_POSTGRES") == "1":
    from .local import DATABASES  # noqa: F401
