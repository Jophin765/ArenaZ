import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
# In production, this must be set via the SECRET_KEY environment variable.
SECRET_KEY = os.environ.get('SECRET_KEY')
if not SECRET_KEY:
    if os.environ.get('DJANGO_PRODUCTION', '').lower() in ('1', 'true', 'yes'):
        raise ImproperlyConfigured(
            'SECRET_KEY environment variable must be set in production.'
        )
    # Development fallback - insecure, never use in production
    SECRET_KEY = 'django-insecure-!@7h*vxyud*+a^_onnw=e2t!rbo4x8#hj70e1+t98n75tf(8k3)'

# SECURITY WARNING: don't run with debug turned on in production!
# Set DEBUG=False in production via the DJANGO_PRODUCTION environment variable.
DEBUG = os.environ.get('DJANGO_PRODUCTION', '').lower() not in ('1', 'true', 'yes')

# In production, configure allowed hosts explicitly.
# For development, allow localhost.
production = os.environ.get('DJANGO_PRODUCTION', '').lower() in ('1', 'true', 'yes')
if production:
    allowed = os.environ.get('ALLOWED_HOSTS', '')
    if not allowed:
        raise ImproperlyConfigured(
            'ALLOWED_HOSTS must be set in production.'
        )
    ALLOWED_HOSTS = [h.strip() for h in allowed.split(',') if h.strip()]
else:
    ALLOWED_HOSTS = ['localhost', '127.0.0.1']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'accounts',
    'teams',
    'tournaments',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'home'
