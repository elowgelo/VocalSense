import os
import sys
import time
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, get_db
import models
from models import User, VocalProfile, RefreshToken, PasswordResetToken
from security import hash_password, create_access_token, create_refresh_token
from main import app
from routers.user import _generate_totp_code
from rate_limiter import limiter

# In-memory or temporary SQLite database for testing
TEST_DB_URL = "sqlite:///./test_auth_sec.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists("./test_auth_sec.db"):
        try:
            os.remove("./test_auth_sec.db")
        except Exception:
            pass


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    try:
        limiter._storage.reset()
    except Exception:
        pass
    yield
    try:
        limiter._storage.reset()
    except Exception:
        pass


@pytest.fixture
def client():
    return TestClient(app)


def test_public_registration_forces_free_tier_and_empty_profile(client):
    """
    Verify public registration enforces tier='free' and role='SINGER',
    and does not fabricate fake vocal profile data (Tenore Lirico / 85.0).
    """
    email = f"freeuser_{uuid.uuid4().hex[:6]}@example.com"
    payload = {
        "name": "Budi Santoso",
        "email": email,
        "password": "SecretPassword123!",
        "tier": "premium",  # Attacker tries to grab free lifetime premium
    }
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["role"] == "SINGER"
    assert data["tier"] == "free"

    # Verify database state
    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        assert user is not None
        assert user.tier == "free"
        assert user.role == "SINGER"

        profile = user.profile
        assert profile is not None
        # Profile should be uncalibrated, NOT fake Tenore Lirico
        assert profile.voice_type is None
        assert profile.stability_score == 0.0
        assert profile.lowest_note is None
        assert profile.highest_note is None
    finally:
        db.close()


def test_google_oauth_rejects_unverified_token(client):
    """
    Calling /api/auth/google with forged/fake token must fail with 401.
    """
    payload = {
        "token": "fake_forged_google_token_12345",
        "email": "victim_admin@vocalsense.ai",
        "name": "Hacker",
    }
    resp = client.post("/api/auth/google", json=payload)
    assert resp.status_code == 401
    assert "tidak valid" in resp.json()["detail"].lower() or "kedaluwarsa" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_google_oauth_verified_flow(client):
    """
    Mock Google verification returning valid verified email.
    """
    mock_payload = {
        "email": "google_verified_user@gmail.com",
        "name": "Google Verified Singer",
        "sub": "1234567890",
    }
    with patch("routers.auth.verify_google_token", new_callable=AsyncMock) as mock_verify:
        mock_verify.return_value = mock_payload

        # 1. Matching email succeeds
        resp = client.post("/api/auth/google", json={
            "token": "valid_google_token_xyz",
            "email": "google_verified_user@gmail.com",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user"]["email"] == "google_verified_user@gmail.com"
        assert data["user"]["tier"] == "free"

        # 2. Mismatched email fails with 401
        resp2 = client.post("/api/auth/google", json={
            "token": "valid_google_token_xyz",
            "email": "impostor@gmail.com",
        })
        assert resp2.status_code == 401


def test_google_oauth_enforces_totp_when_enabled(client):
    """
    If account has 2FA/TOTP enabled, Google SSO must require valid TOTP code.
    """
    secret = "JBSWY3DPEHPK3PXP"
    email = f"totp_google_{uuid.uuid4().hex[:6]}@gmail.com"
    db = TestingSessionLocal()
    try:
        user = User(
            name="2FA Google User",
            email=email,
            password_hash=hash_password("DummyPass123!"),
            role="SINGER",
            tier="free",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        profile = VocalProfile(
            user_id=user.id,
            totp_secret=secret,
            totp_enabled=True,
        )
        db.add(profile)
        db.commit()
    finally:
        db.close()

    mock_payload = {
        "email": email,
        "name": "2FA Google User",
        "sub": "999888777",
    }
    with patch("routers.auth.verify_google_token", new_callable=AsyncMock) as mock_verify:
        mock_verify.return_value = mock_payload

        # Missing TOTP code -> 403 Forbidden TOTP_REQUIRED
        resp = client.post("/api/auth/google", json={
            "token": "mocked_valid_token",
            "email": email,
        })
        assert resp.status_code == 403
        assert "TOTP_REQUIRED" in resp.json()["detail"]

        # Invalid TOTP code -> 401 Unauthorized
        resp_bad = client.post("/api/auth/google", json={
            "token": "mocked_valid_token",
            "email": email,
            "totp_code": "000000",
        })
        assert resp_bad.status_code == 401

        # Valid TOTP code -> 200 OK
        current_step = int(time.time()) // 30
        valid_code = _generate_totp_code(secret, current_step)
        resp_ok = client.post("/api/auth/google", json={
            "token": "mocked_valid_token",
            "email": email,
            "totp_code": valid_code,
        })
        assert resp_ok.status_code == 200
        assert resp_ok.json()["user"]["email"] == email


def test_forgot_password_anti_enumeration_and_no_token_leak(client):
    """
    Forgot password must return generic response without leaking reset_token,
    for both existing and non-existing emails.
    """
    # 1. Non-existent email
    resp_none = client.post("/api/auth/forgot-password", json={"email": "nobody_exists@example.com"})
    assert resp_none.status_code == 200
    data_none = resp_none.json()
    assert "reset_token" not in data_none
    assert "Jika email terdaftar" in data_none["message"]

    # 2. Existing email
    email = f"reset_target_{uuid.uuid4().hex[:6]}@example.com"
    client.post("/api/auth/register", json={
        "name": "Reset Target",
        "email": email,
        "password": "InitialPassword123!",
    })

    resp_exist = client.post("/api/auth/forgot-password", json={"email": email})
    assert resp_exist.status_code == 200
    data_exist = resp_exist.json()
    # CRITICAL: Token must NEVER be returned in response!
    assert "reset_token" not in data_exist
    assert data_exist["message"] == data_none["message"]

    # Verify token record was saved in DB
    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        record = db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used == False
        ).first()
        assert record is not None
        assert len(record.token_hash) == 64  # SHA-256 hash
        exp = record.expires_at.replace(tzinfo=timezone.utc) if record.expires_at.tzinfo is None else record.expires_at
        assert exp > datetime.now(timezone.utc)
    finally:
        db.close()


def test_password_reset_flow_and_session_revocation(client):
    """
    Test resetting password with valid token:
    - Verifies DB hash lookup
    - Updates password
    - Marks token used
    - Revokes active RefreshTokens
    """
    email = f"victim_{uuid.uuid4().hex[:6]}@example.com"
    old_pass = "OldPassword123!"
    new_pass = "BrandNewPassword2026!"

    client.post("/api/auth/register", json={
        "name": "Victim User",
        "email": email,
        "password": old_pass,
    })

    # Log in to get active refresh token
    login_resp = client.post("/api/auth/login", json={"email": email, "password": old_pass})
    assert login_resp.status_code == 200
    refresh_token = login_resp.json()["refresh_token"]

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        # Verify active refresh token exists
        rf = db.query(RefreshToken).filter(RefreshToken.token == refresh_token).first()
        assert rf is not None
        assert rf.revoked is False

        # Simulate forgot password creating token
        raw_token = "secure_reset_token_test_12345"
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        prt = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            used=False,
        )
        db.add(prt)
        db.commit()
    finally:
        db.close()

    # Invalid token reset attempt
    bad_resp = client.post("/api/auth/reset-password", json={
        "token": "invalid_wrong_token",
        "new_password": new_pass,
    })
    assert bad_resp.status_code == 400

    # Valid token reset attempt
    good_resp = client.post("/api/auth/reset-password", json={
        "token": raw_token,
        "new_password": new_pass,
    })
    assert good_resp.status_code == 200

    # Verify DB: token used, password changed, refresh tokens revoked
    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        # Refresh token must be revoked!
        rf = db.query(RefreshToken).filter(RefreshToken.token == refresh_token).first()
        assert rf.revoked is True

        # Token record must be marked used
        rec = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()
        assert rec.used is True

        # Cannot reuse token
        reuse_resp = client.post("/api/auth/reset-password", json={
            "token": raw_token,
            "new_password": "AnotherPassword!",
        })
        assert reuse_resp.status_code == 400
    finally:
        db.close()

    # Old password no longer works
    fail_login = client.post("/api/auth/login", json={"email": email, "password": old_pass})
    assert fail_login.status_code == 401

    # New password works
    success_login = client.post("/api/auth/login", json={"email": email, "password": new_pass})
    assert success_login.status_code == 200


def test_user_change_password_revokes_refresh_tokens(client):
    """
    Changing password via /api/user/change-password must revoke all active refresh tokens.
    """
    email = f"passchange_{uuid.uuid4().hex[:6]}@example.com"
    initial_pass = "InitialPass123!"
    updated_pass = "UpdatedPass456!"

    client.post("/api/auth/register", json={
        "name": "Change Pass User",
        "email": email,
        "password": initial_pass,
    })

    login_resp = client.post("/api/auth/login", json={"email": email, "password": initial_pass})
    access_token = login_resp.json()["access_token"]
    refresh_token = login_resp.json()["refresh_token"]

    db = TestingSessionLocal()
    try:
        rf = db.query(RefreshToken).filter(RefreshToken.token == refresh_token).first()
        assert rf.revoked is False
    finally:
        db.close()

    # Change password
    headers = {"Authorization": f"Bearer {access_token}"}
    change_resp = client.post("/api/user/change-password", headers=headers, json={
        "current_password": initial_pass,
        "new_password": updated_pass,
    })
    assert change_resp.status_code == 200

    # Refresh token must now be revoked
    db = TestingSessionLocal()
    try:
        rf = db.query(RefreshToken).filter(RefreshToken.token == refresh_token).first()
        assert rf.revoked is True
    finally:
        db.close()

    # Using old refresh token to get new access token should fail
    refresh_attempt = client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_attempt.status_code == 401


def test_rate_limiter_blocks_excessive_attempts(client):
    """
    Excessive rapid requests to rate-limited auth endpoints must trigger 429 Too Many Requests.
    """
    email = f"rate_limit_user_{uuid.uuid4().hex[:6]}@example.com"
    # Send 10 rapid login attempts to exceed 5/minute limit
    statuses = []
    for _ in range(10):
        resp = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword!"})
        statuses.append(resp.status_code)

    # At least one of the requests must be blocked with 429
    assert 429 in statuses

