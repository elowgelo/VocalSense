import os
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Optional, List

from fastapi import FastAPI, Request, Response, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from config import ALLOWED_ORIGINS, DATABASE_URL
from database import engine, Base, SessionLocal, get_db
import models
from seed import seed_database
from rate_limiter import limiter

# Routers
from routers.auth import router as auth_router
from routers.user import router as user_router
from routers.vocal import router as vocal_router
from routers.ai_coach import router as ai_coach_router
from routers.billing import router as billing_router
from routers.admin import router as admin_router


def ensure_db_schema():
    Base.metadata.create_all(bind=engine)
    if DATABASE_URL.startswith("sqlite"):
        with engine.connect() as conn:
            # Users table migrations
            res = conn.exec_driver_sql("PRAGMA table_info(users)")
            cols = {row[1] for row in res}
            if "role" not in cols:
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN role VARCHAR(30) DEFAULT 'SINGER'")
            if "tier_expires_at" not in cols:
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN tier_expires_at TIMESTAMP NULL")
            if "is_suspended" not in cols:
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN is_suspended BOOLEAN DEFAULT 0")
            if "updated_at" not in cols:
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN updated_at TIMESTAMP NULL")

            # Reports table migrations
            res = conn.exec_driver_sql("PRAGMA table_info(reports)")
            cols = {row[1] for row in res}
            if "breath_support" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN breath_support FLOAT DEFAULT 0.0")
            if "duration_seconds" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN duration_seconds FLOAT DEFAULT NULL")
            if "sample_rate" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN sample_rate INT DEFAULT 44100")
            if "avg_pitch_cents" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN avg_pitch_cents FLOAT DEFAULT 0.0")
            if "notes_detected" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN notes_detected TEXT NULL")
            if "piano_roll_data" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN piano_roll_data TEXT NULL")
            if "recommendations" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN recommendations TEXT NULL")
            if "acoustic_meta" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN acoustic_meta TEXT NULL")
            if "audio_url" not in cols:
                conn.exec_driver_sql("ALTER TABLE reports ADD COLUMN audio_url VARCHAR(255) NULL")

            # Vocal Profiles table migrations
            res = conn.exec_driver_sql("PRAGMA table_info(vocal_profiles)")
            cols = {row[1] for row in res}
            if "vocal_range_semitones" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN vocal_range_semitones FLOAT DEFAULT 0.0")
            if "stability_score" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN stability_score FLOAT DEFAULT 0.0")
            if "favorite_genre" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN favorite_genre VARCHAR(50) NULL")
            if "avatar_url" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN avatar_url VARCHAR(255) NULL")
            if "avatar_data" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN avatar_data TEXT NULL")
            if "avatar_mime" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN avatar_mime VARCHAR(50) NULL")
            if "username" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN username VARCHAR(60) NULL")
            conn.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS ix_vocal_profiles_username ON vocal_profiles(username)")
            if "institution" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN institution VARCHAR(150) NULL")
            if "bio" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN bio TEXT NULL")
            if "tuning_standard_hz" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN tuning_standard_hz INT DEFAULT 440")
            if "input_device_label" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN input_device_label VARCHAR(150) NULL")
            if "output_device_label" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN output_device_label VARCHAR(150) NULL")
            if "preferred_sample_rate" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN preferred_sample_rate INT DEFAULT 48000")
            if "preferred_buffer_size" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN preferred_buffer_size INT DEFAULT 128")
            if "daily_goal_minutes" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN daily_goal_minutes INT DEFAULT 30")
            if "reminder_time" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN reminder_time VARCHAR(20) DEFAULT '19:00'")
            if "is_public_profile" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN is_public_profile BOOLEAN DEFAULT 1")
            if "share_activity_feed" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN share_activity_feed BOOLEAN DEFAULT 1")
            if "anonymous_pitch_telemetry" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN anonymous_pitch_telemetry BOOLEAN DEFAULT 1")
            if "totp_secret" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN totp_secret VARCHAR(64) NULL")
            if "totp_enabled" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN totp_enabled BOOLEAN DEFAULT 0")
            if "backup_codes_json" not in cols:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN backup_codes_json TEXT NULL")

            # Financial Transactions table migrations
            res = conn.exec_driver_sql("PRAGMA table_info(financial_transactions)")
            cols = {row[1] for row in res}
            if "subtotal_amount" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN subtotal_amount FLOAT NULL")
            if "discount_amount" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN discount_amount FLOAT DEFAULT 0.0")
            if "tax_amount" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN tax_amount FLOAT NULL")
            if "promo_code" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN promo_code VARCHAR(40) NULL")
            if "qr_string" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN qr_string TEXT NULL")
            if "va_number" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN va_number VARCHAR(60) NULL")
            if "expires_at" not in cols:
                conn.exec_driver_sql("ALTER TABLE financial_transactions ADD COLUMN expires_at TIMESTAMP NULL")

            # Global System Config table migrations
            res = conn.exec_driver_sql("PRAGMA table_info(global_system_configs)")
            cols = {row[1] for row in res}
            if "hop_size" not in cols:
                conn.exec_driver_sql("ALTER TABLE global_system_configs ADD COLUMN hop_size INT DEFAULT 512")

            conn.exec_driver_sql(
                "UPDATE financial_transactions SET created_at = settlement_time "
                "WHERE transaction_ref LIKE 'INV-SING-2026-%' AND settlement_time IS NOT NULL"
            )

            conn.commit()
    else:
        # PostgreSQL additive schema migrations (idempotent)
        try:
            with engine.begin() as conn:
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN IF NOT EXISTS avatar_data TEXT NULL")
                conn.exec_driver_sql("ALTER TABLE vocal_profiles ADD COLUMN IF NOT EXISTS avatar_mime VARCHAR(50) NULL")
        except Exception as exc:
            print(f"[VocalSense DB] Non-fatal PostgreSQL migration note: {exc}")

    # Seed initial data
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


# Ensure schema and initial seeds on startup
ensure_db_schema()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure uploads directories exist
    os.makedirs(os.path.join(os.path.dirname(__file__), "uploads", "takes"), exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "uploads", "avatars"), exist_ok=True)
    yield



app = FastAPI(
    title="VocalSense AI Production API",
    version="2.0.0",
    description="Enterprise vocal evaluation, DSP pitch tracking, and intelligent vocal training backend.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Security Headers Middleware
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response


app.add_middleware(SecurityHeadersMiddleware)

# Explicit CORS allowlist
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/health")
@app.get("/api/v1/health")
def health():
    return {"status": "ok"}



# Include routers with and without /v1 prefix for full compatibility
app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(auth_router, prefix="/api/auth")

app.include_router(user_router, prefix="/api/v1/user")
app.include_router(user_router, prefix="/api/user")
app.include_router(user_router, prefix="/api/users")

app.include_router(vocal_router, prefix="/api/v1")
app.include_router(vocal_router, prefix="/api")

app.include_router(ai_coach_router, prefix="/api/v1")
app.include_router(ai_coach_router, prefix="/api")

app.include_router(billing_router, prefix="/api/v1")
app.include_router(billing_router, prefix="/api")

app.include_router(admin_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
