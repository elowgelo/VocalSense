from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# --- Auth Schemas ---
class RegisterIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    tier: Optional[str] = "free"


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)
    totp_code: Optional[str] = None


class RefreshIn(BaseModel):
    refresh_token: str


class GoogleAuthIn(BaseModel):
    token: str
    email: Optional[str] = None
    name: Optional[str] = None
    totp_code: Optional[str] = None


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    tier: str
    is_suspended: bool
    created_at: Optional[datetime] = None
    avatar_url: Optional[str] = None



class TokenOut(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: UserOut


# --- Profile Schemas ---
class ProfileIn(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    username: Optional[str] = Field(None, min_length=2, max_length=60)
    institution: Optional[str] = Field(None, max_length=150)
    bio: Optional[str] = Field(None, max_length=1000)
    lowest_note: Optional[str] = None
    highest_note: Optional[str] = None
    voice_type: Optional[str] = None
    vocal_range: Optional[str] = None
    vocal_type: Optional[str] = None
    favorite_genre: Optional[str] = None
    avatar_url: Optional[str] = None
    tuning_standard_hz: Optional[int] = Field(None, ge=415, le=466)
    input_device_label: Optional[str] = Field(None, max_length=150)
    output_device_label: Optional[str] = Field(None, max_length=150)
    preferred_sample_rate: Optional[int] = Field(None, ge=16000, le=192000)
    preferred_buffer_size: Optional[int] = Field(None, ge=32, le=4096)
    daily_goal_minutes: Optional[int] = Field(None, ge=5, le=240)
    reminder_time: Optional[str] = Field(None, max_length=20)
    is_public_profile: Optional[bool] = None
    share_activity_feed: Optional[bool] = None
    anonymous_pitch_telemetry: Optional[bool] = None


class ChangePasswordIn(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class TotpVerifyIn(BaseModel):
    code: str = Field(..., min_length=6, max_length=16)


class ProfileOut(BaseModel):
    lowest_note: Optional[str] = None
    highest_note: Optional[str] = None
    vocal_range_semitones: Optional[float] = 0.0
    voice_type: Optional[str] = None
    stability_score: Optional[float] = 0.0
    favorite_genre: Optional[str] = None
    avatar_url: Optional[str] = None


# --- Vocal & Report Schemas ---
class TunerCalibrateIn(BaseModel):
    noise_floor_db: Optional[float] = -50.0
    sensitivity: Optional[float] = 1.0


class VocalRangeIn(BaseModel):
    lowest_note: str = Field(..., min_length=2, max_length=5)   # e.g. "C3"
    highest_note: str = Field(..., min_length=2, max_length=5)  # e.g. "A4"
    lowest_freq_hz: Optional[float] = None
    highest_freq_hz: Optional[float] = None


class ReportIn(BaseModel):
    song_title: Optional[str] = "Latihan Vokal"
    overall_score: Optional[float] = 0.0
    pitch_accuracy: Optional[float] = 0.0
    stability: Optional[float] = 0.0
    vibrato: Optional[float] = 0.0
    resonance: Optional[float] = 0.0
    breath_support: Optional[float] = 0.0
    duration_seconds: Optional[float] = None
    sample_rate: Optional[int] = 44100
    avg_pitch_cents: Optional[float] = 0.0
    notes_detected: Optional[str] = None
    anomalies: Optional[str] = None
    piano_roll_data: Optional[str] = None
    recommendations: Optional[str] = None
    acoustic_meta: Optional[str] = None
    audio_url: Optional[str] = None


class ReportCompareIn(BaseModel):
    session_id_a: int
    session_id_b: int


# --- AI Coach Schemas ---
class CurriculumGenerateIn(BaseModel):
    target_weakness: Optional[str] = None
    duration_days: Optional[int] = Field(default=None, ge=1, le=30)
    current_fach: Optional[str] = None


class AiCoachChatIn(BaseModel):
    message: str


class CompleteDayIn(BaseModel):
    day: int
    plan_id: Optional[int] = None




class DrillEvaluateIn(BaseModel):
    drill_type: str = "solfeggio_scale"  # arpeggio, solfeggio_scale, sustained_vowel
    target_notes: List[str]             # e.g. ["C4", "D4", "E4", "F4", "G4"]
    sung_notes: List[str]               # e.g. ["C4", "D4", "Eb4", "F4", "G4"]
    sung_frequencies: Optional[List[float]] = None
    duration_seconds: Optional[float] = 10.0


# --- Billing & Subscription Schemas ---
class CheckoutIn(BaseModel):
    plan_id: str = Field(..., pattern="^(pro_monthly|pro_yearly|premium_monthly|premium_yearly)$")
    payment_method: Optional[str] = "QRIS"
    bank_code: Optional[str] = "bca"
    promo_code: Optional[str] = None


class PromoValidateIn(BaseModel):
    plan_id: str = Field(..., pattern="^(pro_monthly|pro_yearly|premium_monthly|premium_yearly)$")
    promo_code: str = Field(..., min_length=2, max_length=40)


class DokuWebhookOrder(BaseModel):
    invoice_number: str
    amount: float


class DokuWebhookTransaction(BaseModel):
    status: str  # SUCCESS, FAILED, EXPIRED, PENDING, CANCELLED
    date: Optional[str] = None
    original_request_id: Optional[str] = None


class DokuWebhookIn(BaseModel):
    service: Optional[Dict[str, Any]] = None
    acquirer: Optional[Dict[str, Any]] = None
    channel: Optional[Dict[str, Any]] = None
    order: DokuWebhookOrder
    transaction: DokuWebhookTransaction


# --- Admin Console Schemas ---
class UserTierUpdateIn(BaseModel):
    tier: str = Field(..., pattern="^(free|pro|premium)$")
    duration_mode: Optional[str] = Field(default="30d", pattern="^(30d|90d|365d|lifetime)$")
    reason: str = Field(..., min_length=3, max_length=500)


class UserSuspendUpdateIn(BaseModel):
    is_suspended: bool
    reason: str = Field(..., min_length=3, max_length=500)


class GlobalConfigUpdateIn(BaseModel):
    pitch_tolerance_cents: Optional[float] = Field(None, ge=5.0, le=50.0)
    free_tier_duration_limit: Optional[float] = Field(None, ge=30.0, le=600.0)
    free_tier_daily_drills: Optional[int] = Field(None, ge=1, le=50)
    fft_window_size: Optional[int] = Field(None, ge=512, le=8192)
    hop_size: Optional[int] = Field(None, ge=128, le=2048)
    dsp_algorithm: Optional[str] = None
    reason: str = Field(..., min_length=3, max_length=500)
