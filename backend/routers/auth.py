import hashlib
import logging
import os
import re
import secrets
import smtplib
import uuid
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

import config
from database import get_db
from models import User, VocalProfile, RefreshToken, PasswordResetToken, AuditLog
from rate_limiter import limiter
from schemas import (
    RegisterIn, LoginIn, RefreshIn, GoogleAuthIn, ForgotPasswordIn, ResetPasswordIn,
    TokenOut, UserOut
)
from routers.user import verify_totp_code, consume_backup_code
from security import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    verify_refresh_token, get_current_user
)

logger = logging.getLogger("vocalsense.auth")
router = APIRouter(tags=["Authentication"])


async def verify_google_token(token: str) -> dict:
    """
    Verifies a Google ID token or Access Token against Google's OAuth2 tokeninfo endpoints.
    Returns token payload containing verified email and name.
    Raises HTTPException(401) if invalid or unverified.
    """
    if not token or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token autentikasi Google tidak disediakan.",
        )

    clean_token = token.strip()
    data = None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. Try as id_token first
            resp = await client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": clean_token}
            )
            if resp.status_code == 200:
                data = resp.json()
            else:
                # 2. If id_token failed, try as access_token
                resp2 = await client.get(
                    "https://oauth2.googleapis.com/tokeninfo",
                    params={"access_token": clean_token}
                )
                if resp2.status_code == 200:
                    data = resp2.json()
    except httpx.RequestError as exc:
        logger.error(f"Gagal menghubungi server Google OAuth: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Tidak dapat menghubungi server verifikasi Google OAuth.",
        )

    if not data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token Google tidak valid atau telah kedaluwarsa.",
        )

    email = data.get("email")
    email_verified = data.get("email_verified")
    is_verified = (email_verified is True or str(email_verified).lower() == "true")

    if not email or not is_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email Google belum diverifikasi atau tidak tersedia.",
        )

    expected_aud = (os.getenv("GOOGLE_CLIENT_ID") or config.GOOGLE_CLIENT_ID or "").strip()
    if expected_aud:
        token_aud = str(data.get("aud") or data.get("azp") or "").strip()
        if token_aud != expected_aud:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token Google tidak diterbitkan untuk aplikasi VocalSense AI.",
            )

    return {
        "email": email.strip().lower(),
        "name": data.get("name") or data.get("given_name") or "Google Singer",
        "sub": data.get("sub"),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(request: Request, body: RegisterIn, db: Session = Depends(get_db)):
    clean_email = body.email.strip().lower()
    existing = db.query(User).filter(User.email == clean_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email sudah terdaftar dalam sistem.",
        )

    # Public registration strictly forces free tier and SINGER role
    user = User(
        name=body.name.strip(),
        email=clean_email,
        password_hash=hash_password(body.password),
        role="SINGER",
        tier="free",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email sudah terdaftar.")

    db.refresh(user)

    # Initialize uncalibrated vocal profile (no fake Tenore Lirico or 85.0 score)
    profile = VocalProfile(
        user_id=user.id,
        lowest_note=None,
        highest_note=None,
        vocal_range_semitones=0.0,
        voice_type=None,
        stability_score=0.0,
    )
    db.add(profile)
    db.commit()

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "tier": user.tier,
        "is_suspended": user.is_suspended,
        "created_at": user.created_at.isoformat(),
    }


@router.post("/login", response_model=TokenOut)
@limiter.limit("5/minute")
def login(request: Request, body: LoginIn, db: Session = Depends(get_db)):
    clean_email = body.email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau kata sandi tidak valid.",
        )

    if user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ACCOUNT_SUSPENDED: Akun Anda ditangguhkan. Hubungi tim dukungan.",
        )

    if user.profile and user.profile.totp_enabled and user.profile.totp_secret:
        if not body.totp_code:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="TOTP_REQUIRED: Masukkan 6 digit kode Authenticator atau kode cadangan 2FA Anda.",
            )
        valid_totp = verify_totp_code(user.profile.totp_secret, body.totp_code)
        valid_backup = False if valid_totp else consume_backup_code(user.profile, body.totp_code)
        if valid_backup:
            db.commit()
        if not valid_totp and not valid_backup:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Kode 2FA tidak valid atau kedaluwarsa.",
            )

    access_token = create_access_token(user.id, user.role, user.tier)
    refresh_token = create_refresh_token(db, user.id)

    return TokenOut(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.post("/refresh", response_model=TokenOut)
def refresh_token(body: RefreshIn, db: Session = Depends(get_db)):
    rf = verify_refresh_token(db, body.refresh_token)
    user = db.query(User).filter(User.id == rf.user_id).first()
    if not user or user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pengguna tidak aktif atau tidak ditemukan.",
        )

    # Rotate refresh token
    rf.revoked = True
    db.commit()

    new_access = create_access_token(user.id, user.role, user.tier)
    new_refresh = create_refresh_token(db, user.id)

    return TokenOut(
        access_token=new_access,
        refresh_token=new_refresh,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.post("/logout")
def logout(body: Optional[RefreshIn] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body and body.refresh_token:
        db.query(RefreshToken).filter(
            RefreshToken.token == body.refresh_token,
            RefreshToken.user_id == user.id,
        ).update({"revoked": True})
        db.commit()
    return {"status": "ok", "message": "Berhasil logout."}


@router.post("/revoke-other-sessions")
def revoke_other_sessions(
    body: Optional[RefreshIn] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.revoked == False,
    )
    if body and body.refresh_token:
        q = q.filter(RefreshToken.token != body.refresh_token)
    revoked_count = q.update({"revoked": True}, synchronize_session=False)
    db.commit()
    return {
        "status": "ok",
        "revoked_count": revoked_count,
        "message": f"{revoked_count} sesi perangkat lain berhasil dicabut.",
    }


@router.post("/google", response_model=TokenOut)
@limiter.limit("10/minute")
async def google_sso(request: Request, body: GoogleAuthIn, db: Session = Depends(get_db)):
    # FR-003 Google OAuth 2.0 Single Sign-On with verified token check
    payload = await verify_google_token(body.token)
    verified_email = payload["email"]
    verified_name = payload["name"]

    if body.email and body.email.strip().lower() != verified_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email akun Google tidak cocok dengan email permintaan.",
        )

    user = db.query(User).filter(User.email == verified_email).first()
    if not user:
        user = User(
            name=body.name.strip() if (body.name and body.name.strip()) else verified_name,
            email=verified_email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role="SINGER",
            tier="free",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        profile = VocalProfile(
            user_id=user.id,
            lowest_note=None,
            highest_note=None,
            vocal_range_semitones=0.0,
            voice_type=None,
            stability_score=0.0,
        )
        db.add(profile)
        db.commit()

    if user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ACCOUNT_SUSPENDED: Akun Google ditangguhkan. Hubungi tim dukungan.",
        )

    # 2FA / TOTP enforcement on Google SSO
    if user.profile and user.profile.totp_enabled and user.profile.totp_secret:
        if not body.totp_code:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="TOTP_REQUIRED: Masukkan 6 digit kode Authenticator atau kode cadangan 2FA Anda.",
            )
        valid_totp = verify_totp_code(user.profile.totp_secret, body.totp_code)
        valid_backup = False if valid_totp else consume_backup_code(user.profile, body.totp_code)
        if valid_backup:
            db.commit()
        if not valid_totp and not valid_backup:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Kode 2FA tidak valid atau kedaluwarsa.",
            )

    access_token = create_access_token(user.id, user.role, user.tier)
    refresh_token = create_refresh_token(db, user.id)

    return TokenOut(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: Request, body: ForgotPasswordIn, db: Session = Depends(get_db)):
    # FR-004 Password recovery token
    clean_email = body.email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()

    generic_response = {
        "status": "ok",
        "message": "Jika email terdaftar dalam sistem, tautan pemulihan kata sandi telah dikirimkan.",
    }

    if not user or user.is_suspended:
        return generic_response

    # Invalidate previous unused reset tokens for this user
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used == False,
    ).update({"used": True})

    # Cryptographically secure 32-byte token
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)

    reset_record = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        used=False,
    )
    db.add(reset_record)
    db.commit()

    reset_url = f"{config.APP_PUBLIC_URL}/login?reset_token={raw_token}"
    if config.SMTP_HOST:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Pemulihan Kata Sandi - VocalSense AI"
            msg["From"] = config.SMTP_FROM
            msg["To"] = user.email
            msg.set_content(
                f"Halo {user.name},\n\n"
                f"Kami menerima permintaan pemulihan kata sandi untuk akun VocalSense AI Anda.\n"
                f"Gunakan tautan berikut dalam 30 menit:\n\n{reset_url}\n\n"
                f"Jika Anda tidak meminta ini, abaikan email ini."
            )
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
                if config.SMTP_USE_TLS:
                    smtp.starttls()
                if config.SMTP_USER and config.SMTP_PASS:
                    smtp.login(config.SMTP_USER, config.SMTP_PASS)
                smtp.send_message(msg)
        except Exception as exc:
            logger.error(f"Gagal mengirim email pemulihan kata sandi ke {user.email}: {exc}")
    elif not config.IS_PRODUCTION:
        # Dev-only convenience when SMTP is not configured; never log raw tokens in production
        logger.info(f"[DEV AUTH] Password reset link generated for {user.email}: {reset_url}")

    return generic_response


@router.post("/reset-password")
@limiter.limit("5/minute")
def reset_password(request: Request, body: ResetPasswordIn, db: Session = Depends(get_db)):
    # FR-004 Password reset verification
    raw_token = body.token.strip()
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token pemulihan kata sandi tidak boleh kosong.",
        )

    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now_utc = datetime.now(timezone.utc)

    reset_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used == False,
    ).first()

    if not reset_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token pemulihan kata sandi tidak valid atau sudah digunakan.",
        )

    exp = reset_record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if exp < now_utc:
        reset_record.used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token pemulihan kata sandi telah kedaluwarsa. Silakan minta tautan baru.",
        )

    user = db.query(User).filter(User.id == reset_record.user_id).first()
    if not user or user.is_suspended:
        reset_record.used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pengguna tidak valid atau akun ditangguhkan.",
        )

    user.password_hash = hash_password(body.new_password)
    user.updated_at = now_utc
    reset_record.used = True

    # Revoke all active refresh tokens for this user
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.revoked == False,
    ).update({"revoked": True})

    db.add(AuditLog(
        actor_id=user.id,
        target_entity="user",
        target_id=str(user.id),
        action="PASSWORD_RESET",
        reason="Password reset successfully via reset token",
    ))
    db.commit()

    return {
        "status": "ok",
        "message": "Kata sandi berhasil diperbarui. Semua sesi aktif telah dicabut untuk keamanan. Silakan login kembali.",
    }


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return {
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "tier": user.tier,
            "is_suspended": user.is_suspended,
            "created_at": user.created_at.isoformat(),
            "avatar_url": user.profile.resolved_avatar_url() if user.profile else None,
        }
    }
