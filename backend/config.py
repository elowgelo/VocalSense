import os
from typing import List

# Auto-load .env files from backend directory and repo root if present (without clobbering existing system env)
_backend_dir = os.path.dirname(__file__)
for _env_path in (
    os.path.join(_backend_dir, ".env"),
    os.path.join(_backend_dir, "..", ".env"),
):
    if os.path.exists(_env_path):
        try:
            with open(_env_path, "r", encoding="utf-8") as _f:
                for _line in _f:
                    _line = _line.strip()
                    if _line and not _line.startswith("#") and "=" in _line:
                        _k, _v = _line.split("=", 1)
                        _k = _k.strip()
                        _v = _v.strip().strip('"').strip("'")
                        if _k not in os.environ:
                            os.environ[_k] = _v
        except Exception:
            pass

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT == "production"

_default_sqlite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "vocalsense.db")).replace("\\", "/")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_sqlite_path}")
REDIS_URL = os.getenv("REDIS_URL", "").strip()

_INSECURE_SECRET_DEFAULTS = {
    "",
    "vocalsense-production-secret-key-salt-2026-vocal-ai",
    "vocalsense_production_secret_key_change_me_to_random_32_bytes",
    "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b",
}
_raw_secret = (os.getenv("JWT_SECRET") or os.getenv("SECRET_KEY") or "").strip()
if IS_PRODUCTION:
    if _raw_secret in _INSECURE_SECRET_DEFAULTS or len(_raw_secret) < 32:
        raise RuntimeError(
            "SECURITY_ERROR: SECRET_KEY wajib diset minimal 32 karakter acak pada ENVIRONMENT=production. "
            "Generate dengan: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    SECRET_KEY = _raw_secret
else:
    SECRET_KEY = _raw_secret or "vocalsense-dev-only-secret-key-not-for-production-2026"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()

ALLOWED_ORIGINS_STR = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:3001,http://localhost:5173,http://localhost:8000,http://127.0.0.1:3000,http://127.0.0.1:3001,http://127.0.0.1:5173,http://127.0.0.1:8000"
)
ALLOWED_ORIGINS: List[str] = [origin.strip() for origin in ALLOWED_ORIGINS_STR.split(",") if origin.strip()]

MAX_AUDIO_SIZE_MB = int(os.getenv("MAX_AUDIO_SIZE_MB", "25"))
MAX_AUDIO_SIZE_BYTES = MAX_AUDIO_SIZE_MB * 1024 * 1024

# DOKU Checkout Payment Gateway
DOKU_CLIENT_ID = os.getenv("DOKU_CLIENT_ID", "")
DOKU_SECRET_KEY = os.getenv("DOKU_SECRET_KEY", "")
DOKU_IS_PRODUCTION = os.getenv("DOKU_IS_PRODUCTION", "false").lower() in ("1", "true", "yes")
APP_PUBLIC_URL = os.getenv("APP_PUBLIC_URL", "http://localhost:5173").rstrip("/")

# Built-in Server Gemini API Key (Configured by Developer on Server)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Transactional Email (SMTP) for Password Reset & Notifications
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER or "noreply@vocalsense.ai").strip()
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")

# Optional Initial Superadmin Bootstrap (required via env in production)
SUPERADMIN_EMAIL = os.getenv("SUPERADMIN_EMAIL", "").strip().lower()
SUPERADMIN_PASSWORD = os.getenv("SUPERADMIN_PASSWORD", "").strip()

# Tier limits (Anti-Abuse Free Tier: Max 3 total lifetime takes/records, 60s per take. Pro/Premium: Unlimited takes)
FREE_TIER_MAX_TOTAL_TAKES = int(os.getenv("FREE_TIER_MAX_TOTAL_TAKES", "3"))

TIER_DURATION_LIMITS = {
    "free": 60.0,        # Max 60s per session
    "pro": 300.0,        # Max 300s (5 minutes)
    "premium": 900.0,    # Max 900s (15 minutes)
}

TIER_DAILY_LIMITS = {
    "free": 3,           # Anti-abuse: max 3 vocal evaluation takes
    "pro": 100,
    "premium": 1000,
}
