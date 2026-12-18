import os
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Text, Boolean, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="SINGER", nullable=False)  # SINGER, VOCAL_COACH, SUPERADMIN
    tier = Column(String(30), default="free", nullable=False)    # free, pro, premium
    tier_expires_at = Column(DateTime(timezone=True), nullable=True)
    is_suspended = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    profile = relationship("VocalProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")
    transactions = relationship("FinancialTransaction", back_populates="user", cascade="all, delete-orphan")
    practice_plans = relationship("AiPracticePlan", back_populates="user", cascade="all, delete-orphan")
    coach_messages = relationship("CoachMessage", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")

    @property
    def avatar_url(self):
        return self.profile.resolved_avatar_url() if self.profile else None


class VocalProfile(Base):
    __tablename__ = "vocal_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    username = Column(String(60), unique=True, index=True, nullable=True)
    institution = Column(String(150), nullable=True)
    bio = Column(Text, nullable=True)
    lowest_note = Column(String(10), nullable=True)     # e.g. "C3"
    highest_note = Column(String(10), nullable=True)    # e.g. "A4"
    vocal_range_semitones = Column(Float, default=0.0)
    voice_type = Column(String(50), nullable=True)      # e.g. "Tenore Lirico", "Soprano"
    stability_score = Column(Float, default=0.0)
    favorite_genre = Column(String(50), nullable=True)
    avatar_url = Column(String(255), nullable=True)
    avatar_data = Column(Text, nullable=True)       # Persistent base64 image bytes (survives ephemeral container restarts)
    avatar_mime = Column(String(50), nullable=True) # e.g. image/png, image/jpeg, image/webp
    tuning_standard_hz = Column(Integer, default=440, nullable=False)
    input_device_label = Column(String(150), nullable=True)
    output_device_label = Column(String(150), nullable=True)
    preferred_sample_rate = Column(Integer, default=48000, nullable=False)
    preferred_buffer_size = Column(Integer, default=128, nullable=False)
    daily_goal_minutes = Column(Integer, default=30, nullable=False)
    reminder_time = Column(String(20), default="19:00", nullable=False)
    is_public_profile = Column(Boolean, default=True, nullable=False)
    share_activity_feed = Column(Boolean, default=True, nullable=False)
    anonymous_pitch_telemetry = Column(Boolean, default=True, nullable=False)
    totp_secret = Column(String(64), nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)
    backup_codes_json = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="profile")

    def resolved_avatar_url(self):
        """Return avatar_url only if external, backed by persistent DB bytes, or present on local disk."""
        url = self.avatar_url
        if not url:
            return None
        if "/api/v1/user/avatars/" in url:
            if self.avatar_data:
                return url
            fname = os.path.basename(url)
            avatars_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "uploads", "avatars"))
            if os.path.isfile(os.path.join(avatars_dir, fname)):
                return url
            return None
        return url


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    song_title = Column(String(200), nullable=True)
    overall_score = Column(Float, default=0.0)
    pitch_accuracy = Column(Float, default=0.0)
    stability = Column(Float, default=0.0)
    vibrato = Column(Float, default=0.0)
    resonance = Column(Float, default=0.0)
    breath_support = Column(Float, default=0.0)
    duration_seconds = Column(Float, nullable=True)
    sample_rate = Column(Integer, default=44100)
    avg_pitch_cents = Column(Float, default=0.0)
    notes_detected = Column(Text, nullable=True)
    anomalies = Column(Text, nullable=True)        # JSON string
    piano_roll_data = Column(Text, nullable=True)  # JSON string
    recommendations = Column(Text, nullable=True)  # JSON string
    acoustic_meta = Column(Text, nullable=True)    # JSON string (median_f0_hz, jitter, shimmer, waveform_peaks, etc.)
    audio_url = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="reports")


class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_ref = Column(String(60), unique=True, index=True, nullable=False)  # VS-TRX-YYYYMMDD-XXXX
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(String(30), nullable=False)  # pro_monthly, pro_yearly, premium_monthly, premium_yearly
    amount = Column(Float, nullable=False)
    subtotal_amount = Column(Float, nullable=True)
    discount_amount = Column(Float, default=0.0, nullable=True)
    tax_amount = Column(Float, nullable=True)
    promo_code = Column(String(40), nullable=True)
    payment_method = Column(String(50), nullable=True)  # QRIS, Virtual Account, Kartu Kredit, E-Wallet
    status = Column(String(30), default="pending", nullable=False)  # pending, settled, expired, failed
    snap_token = Column(String(255), nullable=True)
    payment_url = Column(String(255), nullable=True)
    qr_string = Column(Text, nullable=True)
    va_number = Column(String(60), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    settlement_time = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="transactions")


class GlobalSystemConfig(Base):
    __tablename__ = "global_system_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pitch_tolerance_cents = Column(Float, default=20.0, nullable=False)
    free_tier_duration_limit = Column(Float, default=60.0, nullable=False)
    free_tier_daily_drills = Column(Integer, default=5, nullable=False)
    fft_window_size = Column(Integer, default=2048, nullable=False)
    hop_size = Column(Integer, default=512, nullable=False)
    dsp_algorithm = Column(String(50), default="YIN_v2.4", nullable=False)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    target_entity = Column(String(50), nullable=False)  # user, system_config, transaction
    target_id = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)        # TIER_OVERRIDE, ACCOUNT_SUSPEND, CONFIG_UPDATE
    reason = Column(Text, nullable=False)
    details_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class AiPracticePlan(Base):
    __tablename__ = "ai_practice_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(150), nullable=False)
    target_weakness = Column(String(100), nullable=False)
    duration_days = Column(Integer, default=14, nullable=False)
    syllabus_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="practice_plans")


class CoachMessage(Base):
    __tablename__ = "coach_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # 'user' or 'ai'
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="coach_messages")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(255), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="refresh_tokens")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="reset_tokens")

