import os
import json
from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file(BASE_DIR / ".env")

DEBUG = os.environ.get("DEBUG", "False").lower() in ("true", "1", "t")
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-autoterra-change-me" if DEBUG else "")
ALLOWED_HOSTS = [v.strip() for v in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else "").split(",") if v.strip()]
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", str(not DEBUG)).lower() == "true"
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
CSRF_TRUSTED_ORIGINS = [v.strip() for v in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if v.strip()]
ORDER_RESERVATION_TTL_HOURS = int(os.environ.get("ORDER_RESERVATION_TTL_HOURS", "24"))

# Firebase Cloud Messaging — path to the service-account JSON from Firebase Console
FCM_SERVICE_ACCOUNT_FILE = os.environ.get(
    "FCM_SERVICE_ACCOUNT_FILE",
    str(BASE_DIR / "firebase-service-account.json"),
)

# General request payload limit; document file size has its own upload handler.
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Разделители разрядов в отчётах: 1 234 567 ₽ вместо 1234567.
    "django.contrib.humanize",
    "corsheaders",
    "api",
]

# Keep startup stable if a local admin theme or environment patch adds an app twice.
INSTALLED_APPS = list(dict.fromkeys(INSTALLED_APPS))

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "api.middleware.ApiStatelessMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

CORS_ALLOWED_ORIGINS = [v.strip() for v in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if v.strip()]
CORS_ALLOW_ALL_ORIGINS = DEBUG  # wildcard only when DEBUG=True (local dev)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]
from corsheaders.defaults import default_headers  # noqa: E402

CORS_ALLOW_HEADERS = [
    *default_headers,
    "x-integration-token",
]

ROOT_URLCONF = "autoterra_backend.urls"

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

WSGI_APPLICATION = "autoterra_backend.wsgi.application"

# Поиск по товарам. Пока URL пуст, работает поиск средствами БД — отдельный
# сервис поднимать не требуется. Задайте адрес, чтобы включить Elasticsearch.
ELASTICSEARCH_URL = os.environ.get("ELASTICSEARCH_URL", "")
ELASTICSEARCH_INDEX = os.environ.get("ELASTICSEARCH_INDEX", "autoterra-products")
ELASTICSEARCH_TIMEOUT = float(os.environ.get("ELASTICSEARCH_TIMEOUT", "3"))

DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite3" if DEBUG else "postgresql")
if DB_ENGINE in ("sqlite3", "django.db.backends.sqlite3"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DB_NAME", str(BASE_DIR / "db.sqlite3")),
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 30},
    }}
else:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "autoterra"),
        "USER": os.environ.get("DB_USER", ""),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "TEST": {"CHARSET": "UTF8", "TEMPLATE": "template0"},
    }}

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Asia/Bishkek"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = os.path.join(BASE_DIR, 'static')
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

HF_API_TOKEN = os.environ.get("HF_API_TOKEN", "")
HF_CHAT_MODEL = os.environ.get("HF_CHAT_MODEL", "openai/gpt-oss-120b:groq")
HF_CHAT_URL = os.environ.get(
    "HF_CHAT_URL",
    "https://router.huggingface.co/v1/chat/completions",
)
HF_CHAT_TIMEOUT = int(os.environ.get("HF_CHAT_TIMEOUT", "45"))

# ── Email (SMTP) ──────────────────────────────────────────────────────────────
# Used to notify the manager by email whenever a new order is placed.
# Credentials live in .env; defaults fall back to the Django console backend so
# local dev without SMTP creds still works (emails are printed to the console).
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True").lower() in ("true", "1", "t")
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "False").lower() in ("true", "1", "t")
EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", "15"))

if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
else:
    # No credentials configured — don't fail, just print to the console.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", EMAIL_BACKEND)

DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "no-reply@autoterra.ru")

# Where new-order notification emails are sent (comma-separated for multiple).
ORDER_NOTIFICATION_EMAILS = [
    addr.strip()
    for addr in os.environ.get("ORDER_NOTIFICATION_EMAILS", "").split(",")
    if addr.strip()
]

# Реферальная программа: подарок начисляется не за регистрацию, а только за
# реальную покупку приглашённого сервиса выше порога (п. 7 ТЗ).
REFERRAL_BONUS_THRESHOLD = int(os.environ.get("REFERRAL_BONUS_THRESHOLD", "30000"))
REFERRAL_BONUS_GIFT = os.environ.get("REFERRAL_BONUS_GIFT", "Сертификат на 5000 ₽")

# Номинал подарка в рублях: попадает на бонусный счёт после согласования и
# уменьшает сумму к оплате в ЮKassa. Ноль — подарок не деньгами.
REFERRAL_BONUS_AMOUNT = Decimal(os.environ.get("REFERRAL_BONUS_AMOUNT", "5000"))

# Базовый адрес для ссылки-приглашения: <база>?ref=<код>. Веб-сборка приложения
# работает на хеш-маршрутах, поэтому /register стоит после #: иначе сервер
# отдаст свой 404, а приложение откроется на экране входа без кода.
REFERRAL_INVITE_BASE_URL = os.environ.get(
    "REFERRAL_INVITE_BASE_URL", "https://autoterra.shop/#/register"
)

# Android App Links: чтобы ссылка-приглашение открывала приложение, а не
# браузер, система при установке скачивает /.well-known/assetlinks.json и
# сверяет отпечаток подписи APK с тем, что здесь. Не совпало — ссылка уходит
# в браузер. Отпечаток берётся из keytool по релизному хранилищу ключей.
ANDROID_APP_PACKAGE = os.environ.get("ANDROID_APP_PACKAGE", "com.example.autoterra")
ANDROID_APP_FINGERPRINTS = [
    value.strip().upper()
    for value in os.environ.get("ANDROID_APP_FINGERPRINTS", "").split(",")
    if value.strip()
]

# Куда уходит письмо о регистрации нового клиента. Через запятую — несколько
# адресов. Пусто — используется ящик по умолчанию, зашитый в код.
REGISTRATION_NOTIFICATION_EMAILS = [
    addr.strip()
    for addr in os.environ.get(
        "REGISTRATION_NOTIFICATION_EMAILS", "zavtoterra@yandex.ru"
    ).split(",")
    if addr.strip()
]

# Additional registration-only recipients; primary recipients stay unchanged.
REGISTRATION_NOTIFICATION_COPY_EMAILS = [
    addr.strip() for addr in os.environ.get(
        "REGISTRATION_NOTIFICATION_COPY_EMAILS", "avtoperm1@gmail.com"
    ).split(",") if addr.strip()
]

# ── Payments: YooKassa (ЮKassa / YooMoney для бизнеса) ─────────────────────────
# shopId и секретный ключ берутся из личного кабинета ЮKassa.
# https://yookassa.ru/my  → Настройки → Магазин.
YOOKASSA_SHOP_ID = os.environ.get("YOOKASSA_SHOP_ID", "")
YOOKASSA_SECRET_KEY = os.environ.get("YOOKASSA_SECRET_KEY", "")
YOOKASSA_API_URL = os.environ.get("YOOKASSA_API_URL", "https://api.yookassa.ru/v3")
YOOKASSA_RECEIPT_EMAIL = os.environ.get("YOOKASSA_RECEIPT_EMAIL", DEFAULT_FROM_EMAIL)
# Куда вернётся пользователь после оплаты (deep-link в приложение или веб-страница)
YOOKASSA_RETURN_URL = os.environ.get("YOOKASSA_RETURN_URL", "https://autoterra.shop/api/payments/yookassa/return/")
# Точные HTTPS-origin веб-сайтов, которым разрешён клиентский returnUrl.
YOOKASSA_WEB_RETURN_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("YOOKASSA_WEB_RETURN_ORIGINS", "").split(",")
    if origin.strip()
]
# Webhook проверяется повторным запросом к API ЮKassa, отдельного секрета нет.

PASSWORD_RESET_TIMEOUT = 15 * 60


# Must be outside MEDIA_ROOT and any web-server public alias.
PRIVATE_KNOWLEDGE_ROOT = Path(os.environ.get("PRIVATE_KNOWLEDGE_ROOT", str(BASE_DIR / "private_knowledge")))
KNOWLEDGE_MAX_FILE_SIZE = 25 * 1024 * 1024
KNOWLEDGE_PROCESS_TIMEOUT = 120
KNOWLEDGE_MAX_EXTRACTED_CHARS = 5_000_000

# Public folder + API key by default; optional service-account file takes priority.
GOOGLE_DRIVE_KNOWLEDGE_FOLDER_ID = os.environ.get('GOOGLE_DRIVE_KNOWLEDGE_FOLDER_ID', '')
GOOGLE_DRIVE_API_KEY = os.environ.get('GOOGLE_DRIVE_API_KEY', '')
GOOGLE_DRIVE_CREDENTIALS_FILE = os.environ.get('GOOGLE_DRIVE_CREDENTIALS_FILE', '')
GOOGLE_DRIVE_REQUEST_TIMEOUT = int(os.environ.get('GOOGLE_DRIVE_REQUEST_TIMEOUT', '30'))
GOOGLE_DRIVE_DOWNLOAD_TIMEOUT = int(os.environ.get('GOOGLE_DRIVE_DOWNLOAD_TIMEOUT', '120'))
GOOGLE_DRIVE_MAX_FILES = int(os.environ.get('GOOGLE_DRIVE_MAX_FILES', '10000'))


# Optional domain vocabulary extension, e.g. {"brand_alias": ["alias", "brand"]}.
# These are retrieval aliases, never technical facts or product recommendations.
AI_DOMAIN_SYNONYMS = json.loads(os.environ.get('AI_DOMAIN_SYNONYMS', '{}'))
if not isinstance(AI_DOMAIN_SYNONYMS, dict) or any(
    not isinstance(key, str) or not isinstance(values, list) or not values
    or len(values) > 20 or any(not isinstance(value, str) or not value.strip() or len(value) > 100 for value in values)
    for key, values in AI_DOMAIN_SYNONYMS.items()
):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('AI_DOMAIN_SYNONYMS must map names to nonempty lists of short strings')

# Public Django origin; route /order-action/ to the backend at the proxy.
ORDER_EMAIL_ACTION_BASE_URL = os.environ.get("ORDER_EMAIL_ACTION_BASE_URL", "https://autoterra.shop")

# Enable only behind a trusted proxy that overwrites X-Forwarded-Proto.
if os.environ.get("TRUST_PROXY_HTTPS", "False").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Email recovery reuses the SMTP configuration above. Enable after frontend is ready.
PASSWORD_RESET_URL = os.environ.get("PASSWORD_RESET_URL", "")
PASSWORD_RECOVERY_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Absolute links must use the public backend origin, independently of proxy headers.
PRODUCT_PHOTO_BASE_URL = os.environ.get("PRODUCT_PHOTO_BASE_URL", "https://autoterra.shop")
