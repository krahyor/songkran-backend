import environ
from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F403
from .base import BASE_DIR

env = environ.Env()
env.read_env(BASE_DIR / ".env", overwrite=False)
DEBUG = True
EXPOSE_API_DOCS = True
SECRET_KEY = env.str("DJANGO_SECRET_KEY", default="") or get_random_secret_key()
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "[::1]"])
if "DJANGO_DATABASE_URL" in env.ENVIRON:
    DATABASES = {"default": env.db("DJANGO_DATABASE_URL")}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "songkran",
            "USER": "songkran",
            "PASSWORD": env.str("POSTGRES_PASSWORD"),
            "HOST": "127.0.0.1",
            "PORT": 5432,
        }
    }
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env.str("DJANGO_REDIS_URL", default="redis://127.0.0.1:6379/0"),
        "KEY_PREFIX": "songkran",
    }
}
