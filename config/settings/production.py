import environ
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

env = environ.Env()
SECRET_KEY = env.str("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
DATABASES = {"default": env.db("DJANGO_DATABASE_URL")}
if not SECRET_KEY.strip() or not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Set a private DJANGO_SECRET_KEY and explicit DJANGO_ALLOWED_HOSTS.")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
