import io
import os
import sys
import uuid
import json
from datetime import datetime, timezone, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, get_db
import models
from models import User, VocalProfile, FinancialTransaction, AuditLog, GlobalSystemConfig, RefreshToken, Report
from security import hash_password, create_access_token
from main import app
from rate_limiter import limiter
from routers.billing import generate_doku_signature, generate_doku_digest
from routers.admin import _compute_real_spectrum_bands, _measure_dsp_benchmark_ms
from config import TIER_DURATION_LIMITS

TEST_DB_URL = "sqlite:///./test_billing_admin.db"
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
    if os.path.exists("./test_billing_admin.db"):
        try:
            os.remove("./test_billing_admin.db")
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


def create_user(db, email_prefix="user", role="SINGER", tier="free", expires_at=None):
    email = f"{email_prefix}_{uuid.uuid4().hex[:6]}@example.com"
    u = User(
        name="Billing Admin Tester",
        email=email,
        password_hash=hash_password("Password123!"),
        role=role,
        tier=tier,
        tier_expires_at=expires_at,
        is_suspended=False,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_doku_hmac_sha256_signature_and_digest():
    """Verify DOKU Jokul HMAC-SHA256 signature generation for POST (with Digest) and GET (without Digest)."""
    client_id = "BRN-TEST-123456"
    secret_key = "SK-TEST-SECRET-KEY"
    req_id = "req-001"
    ts = "2026-12-01T07:00:00Z"
    body = b'{"order":{"invoice_number":"VS-TRX-001","amount":87690}}'

    digest = generate_doku_digest(body)
    assert len(digest) == 44  # Base64 SHA-256 is 44 chars

    sig_post = generate_doku_signature(
        client_id=client_id,
        request_id=req_id,
        request_timestamp=ts,
        request_target="/checkout/v1/payment",
        secret_key=secret_key,
        raw_body=body,
    )
    assert sig_post.startswith("HMACSHA256=")
    assert len(sig_post) == len("HMACSHA256=") + 44

    sig_get = generate_doku_signature(
        client_id=client_id,
        request_id=req_id,
        request_timestamp=ts,
        request_target="/orders/v1/status/VS-TRX-001",
        secret_key=secret_key,
        raw_body=None,
    )
    assert sig_get.startswith("HMACSHA256=")
    assert sig_get != sig_post


def test_cancel_subscription_updates_database(client):
    """POST /api/subscriptions/cancel must record audit log and update DB tier status."""
    db = TestingSessionLocal()
    try:
        # 1. Free tier user
        free_u = create_user(db, email_prefix="free_user", tier="free")
        free_tok = create_access_token(free_u.id, free_u.role, free_u.tier)
        resp = client.post("/api/subscriptions/cancel", headers={"Authorization": f"Bearer {free_tok}"})
        assert resp.status_code == 200
        assert resp.json()["tier"] == "free"

        # 2. Expired Pro user -> should revert to free
        expired_date = datetime.now(timezone.utc) - timedelta(days=2)
        pro_expired = create_user(db, email_prefix="pro_exp", tier="pro", expires_at=expired_date)
        pro_tok = create_access_token(pro_expired.id, pro_expired.role, pro_expired.tier)

        cancel_resp = client.post("/api/subscriptions/cancel", headers={"Authorization": f"Bearer {pro_tok}"})
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["tier"] == "free"

        # Verify DB updated
        db.commit()
        db.refresh(pro_expired)
        assert pro_expired.tier == "free"

        # 3. Active Pro user with future expiry -> cancels auto-renew, remains pro until expiry, logged in audit
        future_date = datetime.now(timezone.utc) + timedelta(days=15)
        pro_active = create_user(db, email_prefix="pro_act", tier="pro", expires_at=future_date)
        act_tok = create_access_token(pro_active.id, pro_active.role, pro_active.tier)

        act_resp = client.post("/api/subscriptions/cancel", headers={"Authorization": f"Bearer {act_tok}"})
        assert act_resp.status_code == 200
        assert act_resp.json()["tier"] == "pro"
        assert act_resp.json()["expires_at"] is not None

        db.commit()
        db.refresh(pro_active)
        assert pro_active.tier == "pro"
        assert pro_active.tier_expires_at is not None

        # Verify Audit Log created for pro_active
        audit = db.query(AuditLog).filter(
            AuditLog.actor_id == pro_active.id,
            AuditLog.action == "SUBSCRIPTION_CANCEL",
        ).first()
        assert audit is not None
        assert "pro" in audit.details_json
    finally:
        db.close()


def test_admin_honest_metrics_and_real_ids(client):
    """Admin console must present honest active users count, unshifted IDs, and real DSP benchmark."""
    db = TestingSessionLocal()
    try:
        admin_u = create_user(db, email_prefix="superadmin", role="SUPERADMIN")
        regular_u = create_user(db, email_prefix="regular", role="SINGER")
        admin_tok = create_access_token(admin_u.id, admin_u.role, admin_u.tier)

        # Query admin users
        resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {admin_tok}"})
        assert resp.status_code == 200
        data = resp.json()

        # ID format must be USR-0001 (NOT 84900+)
        users = data["users"]
        assert len(users) >= 2
        for u in users:
            raw_id = u["raw_id"]
            expected_id_str = f"USR-{raw_id:04d}"
            assert u["id"] == expected_id_str
            assert "849" not in u["id"] or raw_id >= 849

        # Search by USR-ID works
        search_target = f"USR-{regular_u.id:04d}"
        search_resp = client.get(f"/api/admin/users?q={search_target}", headers={"Authorization": f"Bearer {admin_tok}"})
        assert search_resp.status_code == 200
        matched = search_resp.json()["users"]
        assert any(u["raw_id"] == regular_u.id for u in matched)

        # Executive summary active_30d_users must be honest count
        exec_sum = data["executive_summary"]
        assert "active_30d_users" in exec_sum
        # Since these users just registered/authenticated, active_30d_users must be <= total users
        assert exec_sum["active_30d_users"] <= exec_sum["total_users"]

        # Telemetry spectrum bands must return 24 bands without fake formulas
        bands = _compute_real_spectrum_bands(db)
        assert len(bands) == 24
        assert bands[0]["freq_label"] == "60Hz"
        assert bands[-1]["freq_label"] == "16kHz"

        # DSP benchmark must run real analyze_audio_signal and report real ms latency > 0
        ms = _measure_dsp_benchmark_ms(2048, 512)
        assert ms > 0.05
    finally:
        db.close()


def test_tier_duration_quota_alignment():
    """Verify tier duration limits are strictly 60s (free), 300s (pro), 900s (premium)."""
    assert TIER_DURATION_LIMITS["free"] == 60.0
    assert TIER_DURATION_LIMITS["pro"] == 300.0
    assert TIER_DURATION_LIMITS["premium"] == 900.0


def test_dockerignore_security_exclusions():
    """Verify .dockerignore blocks sensitive credentials and storage directories."""
    backend_dockerignore = os.path.join(os.path.dirname(__file__), ".dockerignore")
    assert os.path.exists(backend_dockerignore)
    with open(backend_dockerignore, "r", encoding="utf-8") as f:
        content = f.read()
    assert ".env" in content
    assert "uploads/" in content
