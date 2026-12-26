"""
Settings for the "Standard logon" tutorial series.

Every value that differs between your laptop and a real server is read from
the environment (or from backend/.env while developing). The code never
changes between environments; only the environment does.

Defaults are SECURE: DEBUG is off unless you switch it on, and there is no
built-in secret key to forget about.
"""
import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


# --- Reading the environment ------------------------------------------------

def load_env_file(path):
    """Load KEY=value lines from a file into os.environ.

    setdefault means a variable that is already set (by systemd, Docker or
    your shell) wins over the file. The file only fills in what is missing.
    """
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


load_env_file(BASE_DIR / ".env")


# --- Core -------------------------------------------------------------------

DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key-never-use-on-a-server"
    else:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY is not set. For development, copy "
            "backend/.env.example to backend/.env."
        )

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "allauth",           # django-allauth: registration, login, email verification
    "allauth.account",
    "allauth.headless",  # its JSON API, for the Vue front end (no pages of its own)
    "core",     # the shared service layer and the project's own endpoints
    "tracker",  # spadetrack: follows one request through the code (off unless enabled)
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Must come after authentication: the tracker asks "who is this user?"
    # before it decides whether to record the request.
    "tracker.middleware.TrackerMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# --- Database ---------------------------------------------------------------
# SQLite until DB_NAME is set; then Postgres. Moving to Postgres is a change
# to the environment, not to the code.

if env("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DB_NAME"),
            "USER": env("DB_USER", ""),
            "PASSWORD": env("DB_PASSWORD", ""),
            "HOST": env("DB_HOST", "localhost"),
            "PORT": env("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Passwords --------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Password hashing is deliberately slow, which makes login tests crawl.
# While running the tests only, use a fast (insecure) hasher.
if "test" in sys.argv:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


# --- Time, language, static files -------------------------------------------

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"   # where collectstatic gathers files for Nginx


# --- Email ------------------------------------------------------------------
# Printed to the terminal unless the environment names a real backend.

EMAIL_BACKEND = env("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = env("DJANGO_DEFAULT_FROM_EMAIL", "noreply@example.com")

# Where links in emails point: the Vue dev server while developing.
FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5274")


# --- Accounts (django-allauth) ----------------------------------------------
# allauth does the real work: registration, login, logout and email
# verification. "Headless" means it has no pages of its own, only a JSON API
# that the Vue front end calls, so every page a person sees is ours.

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",             # the admin still logs in with this
    "allauth.account.auth_backends.AuthenticationBackend",   # allauth's login by email
]

HEADLESS_ONLY = True             # switch off allauth's own HTML pages
HEADLESS_CLIENTS = ("browser",)  # Vue runs in a browser: session cookie plus CSRF token

# Log in with the email address; there is no username to remember.
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*"]

# A new account cannot log in until the person has clicked the link we email.
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[Standard logon] "

# The pages the emailed links open. They are Vue pages, so they start with
# FRONTEND_URL. {key} is filled in by allauth. (The password-reset page is
# built in a later episode; its address is listed now so allauth never has to
# guess it.)
HEADLESS_FRONTEND_URLS = {
    "account_confirm_email": FRONTEND_URL + "/account/verify-email/{key}",
    "account_reset_password_from_key": FRONTEND_URL + "/account/password/reset/key/{key}",
    "account_signup": FRONTEND_URL + "/register",
}

# Our hook into allauth: it marks each step for the tracker (core/adapters.py).
ACCOUNT_ADAPTER = "core.adapters.AccountAdapter"

# Behind nginx, allauth must be told how many proxies to trust, or it cannot
# work out the visitor's address (gunicorn on a Unix socket reports none) and
# refuses with a 403. 0 for the dev server, 1 on the droplet (nginx).
# nginx appends the real address to X-Forwarded-For; allauth reads that entry.
ALLAUTH_TRUSTED_PROXY_COUNT = int(env("ALLAUTH_TRUSTED_PROXY_COUNT", "0"))


# --- Tracker (spadetrack) ---------------------------------------------------
# Off unless TRACKER_ENABLED is set in the environment. Even when on, a request
# is traced only if it also sends the header  X-Tracker: 1  and the rule below
# says yes. A trace records real values from a live request, so the defaults
# are strict and every opening is development-only.

TRACKER_ENABLED = env_bool("TRACKER_ENABLED", False)

# Who may trace and who may read traces. The default rule is "logged-in staff
# only". dev_authorise is that rule PLUS two narrow openings that work only
# while DEBUG is on and only from this machine; with DEBUG off it behaves
# exactly like the default, so it is safe to name here on every server.
TRACKER_AUTHORISE = "tracker.policy.dev_authorise"

# Paths that people who are not logged in may trace (development only). The
# health check needs no login, and neither do sign-up and log-in themselves:
# nobody is logged in until they have finished.
TRACKER_DEV_ANON_PREFIXES = ["/api/health/", "/api/auth/"]

# Lets the trace viewer answer read requests without a staff login. Follows
# DEBUG, so it can never be on in production. It is held shut while the tests
# run: the tracker's own tests check that the viewer is closed unless a test
# opens it, and they must not depend on what your .env says.
TRACKER_DEV_ALLOW_VIEWER = DEBUG and "test" not in sys.argv


# --- HTTPS ------------------------------------------------------------------
# Off until the site really is served over HTTPS. Secure cookies and the SSL
# redirect would break login on plain HTTP, so they have their own switch
# (separate from DEBUG) that you flip once the certificate is in place.

HTTPS = env_bool("DJANGO_HTTPS", False)
if HTTPS:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "3600"))
    # Nginx terminates HTTPS and tells Django so with this header. Only safe
    # because Nginx sets it; never trust it on a server reachable directly.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
