import os
import sys
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, get_db
import models
from models import User, VocalProfile, Report, FinancialTransaction, AuditLog
from security import hash_password, create_access_token
from main import app
from rate_limiter import limiter

TEST_DB_URL = "sqlite:///./test_backend_e2e.db"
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
    if os.path.exists("./test_backend_e2e.db"):
        try:
            os.remove("./test_backend_e2e.db")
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


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_auth_and_profile(client):
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    # Register free user
    reg_res = client.post(
        "/api/auth/register",
        json={"name": "Singer Free", "email": unique_email, "password": "password123", "tier": "free"},
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["email"] == unique_email
    assert user_data["tier"] == "free"

    # Login
    login_res = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": "password123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Profile update
    prof_put = client.put(
        "/api/user/profile",
        headers=headers,
        json={"lowest_note": "A2", "highest_note": "C5", "voice_type": "Tenor"},
    )
    assert prof_put.status_code == 200
    assert prof_put.json()["profile"]["voice_type"] == "Tenor"

    # Profile get
    prof_get = client.get("/api/user/profile", headers=headers)
    assert prof_get.status_code == 200
    assert prof_get.json()["profile"]["lowest_note"] == "A2"


def test_5_pillar_report_and_tier_limits(client):
    unique_email = f"free_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"name": "Free Vocalist", "email": unique_email, "password": "password123", "tier": "free"},
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": "password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Successful 5-pillar report within 60s limit
    report_data = {
        "song_title": "Vocal Drill #1",
        "overall_score": 85.5,
        "pitch_accuracy": 88.0,
        "stability": 84.0,
        "vibrato": 78.5,
        "resonance": 82.0,
        "breath_support": 86.5,
        "duration_seconds": 45.0,
        "anomalies": '[{"start": 12.4, "note": "G4", "cents": -22, "type": "flat"}]',
        "audio_url": None,
    }
    rep_res = client.post("/api/reports", headers=headers, json=report_data)
    assert rep_res.status_code == 201
    rep_json = rep_res.json()
    assert rep_json["breath_support"] == 86.5
    assert rep_json["duration_seconds"] == 45.0

    # 2. Free user exceeds 60s limit -> 403 Forbidden
    over_limit_data = {
        "song_title": "Too Long Take",
        "duration_seconds": 75.0,
    }
    over_res = client.post("/api/reports", headers=headers, json=over_limit_data)
    assert over_res.status_code == 403
    assert "QUOTA_EXCEEDED_TIER_FREE" in over_res.json()["detail"] or "melampaui batas kuota" in over_res.json()["detail"]

    # 3. Check reports history contains 5 pillars
    hist_res = client.get("/api/reports/history", headers=headers)
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) == 1
    item = history[0]
    assert item["song_title"] == "Vocal Drill #1"
    assert item["breath_support"] == 86.5
    assert item["resonance"] == 82.0
    assert item["duration_seconds"] == 45.0

    # 4. Clear history
    del_res = client.delete("/api/reports/history", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "ok"
    assert del_res.json()["deleted_count"] == 1

    # 5. Subsequent history check is empty
    empty_hist = client.get("/api/reports/history", headers=headers)
    assert empty_hist.status_code == 200
    assert len(empty_hist.json()) == 0


def test_free_tier_daily_drill_limit(client):
    unique_email = f"free_daily_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"name": "Daily Free Vocalist", "email": unique_email, "password": "password123", "tier": "free"},
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": unique_email, "password": "password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Submit 3 sessions within 60s (allowed limit is 3 for free tier trial)
    for i in range(3):
        res = client.post(
            "/api/reports",
            headers=headers,
            json={"song_title": f"Drill #{i+1}", "duration_seconds": 20.0, "overall_score": 85.0},
        )
        assert res.status_code == 201

    # 4th evaluation session -> rejected with 403
    fourth_res = client.post(
        "/api/reports",
        headers=headers,
        json={"song_title": "Drill #4 Over Limit", "duration_seconds": 20.0, "overall_score": 85.0},
    )
    assert fourth_res.status_code == 403
    assert "QUOTA_EXCEEDED_TIER_FREE" in fourth_res.json()["detail"] or "DAILY_EVALUATION_LIMIT_EXCEEDED" in fourth_res.json()["detail"]


def test_pro_and_premium_tiers(client):
    pro_email = f"pro_{uuid.uuid4().hex[:8]}@example.com"
    # Create pro user directly in DB
    db = TestingSessionLocal()
    try:
        pro_user = User(
            name="Pro Vocalist",
            email=pro_email,
            password_hash=hash_password("password123"),
            role="SINGER",
            tier="pro",
        )
        db.add(pro_user)
        db.commit()
    finally:
        db.close()

    login_res = client.post(
        "/api/auth/login",
        json={"email": pro_email, "password": "password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Pro allows takes up to 300s (e.g. 240s)
    ok_res = client.post(
        "/api/reports",
        headers=headers,
        json={"song_title": "Pro Long Take", "duration_seconds": 240.0, "breath_support": 90.0},
    )
    assert ok_res.status_code == 201
    rep_id = ok_res.json()["id"]

    # Pro cannot export MIDI (Premium only feature)
    midi_pro = client.get(f"/api/reports/{rep_id}/midi", headers=headers)
    assert midi_pro.status_code == 403
    assert "TIER_FEATURE_RESTRICTED" in midi_pro.json()["detail"]

    # Create Premium User in DB
    prem_email = f"prem_{uuid.uuid4().hex[:8]}@example.com"
    db = TestingSessionLocal()
    try:
        prem_user = User(
            name="Premium Vocalist",
            email=prem_email,
            password_hash=hash_password("password123"),
            role="SINGER",
            tier="premium",
        )
        db.add(prem_user)
        db.commit()
    finally:
        db.close()

    login_p = client.post(
        "/api/auth/login",
        json={"email": prem_email, "password": "password123"},
    )
    p_token = login_p.json()["access_token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}

    prem_rep = client.post(
        "/api/reports",
        headers=p_headers,
        json={"song_title": "Opera Aria Take", "duration_seconds": 300.0, "overall_score": 98.0},
    )
    assert prem_rep.status_code == 201
    prem_rep_id = prem_rep.json()["id"]

    # Premium can export MIDI
    midi_prem = client.get(f"/api/reports/{prem_rep_id}/midi", headers=p_headers)
    assert midi_prem.status_code == 200
    assert midi_prem.headers["content-type"] == "audio/midi"
    assert midi_prem.content.startswith(b"MThd")


def test_rbac_and_admin_security(client):
    # 1. Regular user gets 403 on admin endpoints
    singer_email = f"singer_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"name": "Regular Singer", "email": singer_email, "password": "password123"},
    )
    login_s = client.post(
        "/api/auth/login",
        json={"email": singer_email, "password": "password123"},
    )
    s_token = login_s.json()["access_token"]
    s_headers = {"Authorization": f"Bearer {s_token}"}

    forbidden_users = client.get("/api/v1/admin/users", headers=s_headers)
    assert forbidden_users.status_code == 403

    forbidden_analytics = client.get("/api/v1/admin/analytics", headers=s_headers)
    assert forbidden_analytics.status_code == 403

    # 2. Superadmin setup in test DB
    admin_email = f"admin_{uuid.uuid4().hex[:6]}@vocalsense.ai"
    admin_pass = "AdminSecret2026!"
    db = TestingSessionLocal()
    try:
        admin_user = User(
            name="Super Admin",
            email=admin_email,
            password_hash=hash_password(admin_pass),
            role="SUPERADMIN",
            tier="premium",
        )
        db.add(admin_user)
        db.commit()
    finally:
        db.close()

    admin_login = client.post(
        "/api/auth/login",
        json={"email": admin_email, "password": admin_pass},
    )
    assert admin_login.status_code == 200
    a_token = admin_login.json()["access_token"]
    a_headers = {"Authorization": f"Bearer {a_token}"}

    # Superadmin can list users
    admin_users = client.get("/api/v1/admin/users", headers=a_headers)
    assert admin_users.status_code == 200
    data = admin_users.json()
    assert data["total"] >= 1

    # Superadmin can update user tier with audit log
    reg_user_id = login_s.json()["user"]["id"]
    tier_up = client.put(
        f"/api/v1/admin/users/{reg_user_id}/tier",
        headers=a_headers,
        json={"tier": "pro", "reason": "Beasiswa Konservatori Vokal"},
    )
    assert tier_up.status_code == 200
    assert tier_up.json()["tier"] == "pro"

    # Superadmin can suspend and unsuspend user
    susp_res = client.put(
        f"/api/v1/admin/users/{reg_user_id}/suspend",
        headers=a_headers,
        json={"is_suspended": True, "reason": "Pelanggaran pedoman komunitas vokal"},
    )
    assert susp_res.status_code == 200

    # Suspended user cannot access protected endpoints
    blocked_res = client.get("/api/user/profile", headers=s_headers)
    assert blocked_res.status_code == 403
    assert "ACCOUNT_SUSPENDED" in blocked_res.json()["detail"]

    # Superadmin un-suspends user
    unsusp_res = client.put(
        f"/api/v1/admin/users/{reg_user_id}/suspend",
        headers=a_headers,
        json={"is_suspended": False, "reason": "Banding disetujui"},
    )
    assert unsusp_res.status_code == 200

    # Un-suspended user can access again
    ok_res = client.get("/api/user/profile", headers=s_headers)
    assert ok_res.status_code == 200


def test_billing_and_webhook(client, monkeypatch):
    import json as _json
    from routers.billing import generate_doku_signature

    # Configure deterministic test DOKU credentials for webhook verification
    test_client_id = "BRN-TEST-VOCALSENSE"
    test_secret_key = "SK-TEST-VOCALSENSE-SECRET"
    monkeypatch.setenv("DOKU_CLIENT_ID", "")
    monkeypatch.setenv("DOKU_SECRET_KEY", "")
    monkeypatch.setenv("DOKU_IS_PRODUCTION", "false")

    singer_email = f"payer_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"name": "Paying Singer", "email": singer_email, "password": "password123", "tier": "free"},
    )
    login_s = client.post(
        "/api/auth/login",
        json={"email": singer_email, "password": "password123"},
    )
    s_token = login_s.json()["access_token"]
    s_headers = {"Authorization": f"Bearer {s_token}"}

    # Checkout Pro plan (sandbox offline mode without live network call)
    checkout_res = client.post(
        "/api/subscriptions/checkout",
        headers=s_headers,
        json={"plan_id": "pro_monthly", "payment_method": "QRIS"},
    )
    assert checkout_res.status_code == 200
    checkout_data = checkout_res.json()
    order_id = checkout_data["order_id"]
    order_amount = checkout_data["amount"]
    assert order_id.startswith("VS-TRX-")
    assert checkout_data["provider"] == "doku"

    # Now enable test DOKU credentials to verify signed webhook
    monkeypatch.setenv("DOKU_CLIENT_ID", test_client_id)
    monkeypatch.setenv("DOKU_SECRET_KEY", test_secret_key)

    wh_path = "/api/payments/doku/webhook"
    wh_payload = {
        "service": {"id": "QRIS"},
        "acquirer": {"id": "DOKU"},
        "channel": {"id": "QRIS"},
        "order": {"invoice_number": order_id, "amount": order_amount},
        "transaction": {"status": "SUCCESS", "date": "2026-12-01T07:00:00Z"},
    }
    raw_body = _json.dumps(wh_payload, separators=(",", ":")).encode("utf-8")
    req_id = "doku-wh-001"
    ts = "2026-12-01T07:00:00Z"
    valid_sig = generate_doku_signature(
        client_id=test_client_id,
        request_id=req_id,
        request_timestamp=ts,
        request_target=wh_path,
        secret_key=test_secret_key,
        raw_body=raw_body,
    )
    wh_headers = {
        "Content-Type": "application/json",
        "Client-Id": test_client_id,
        "Request-Id": req_id,
        "Request-Timestamp": ts,
        "Signature": valid_sig,
    }

    # 1. Invalid signature must be rejected (401)
    bad_res = client.post(wh_path, content=raw_body, headers={**wh_headers, "Signature": "HMACSHA256=invalid"})
    assert bad_res.status_code == 401

    # 2. Valid DOKU webhook settles transaction and upgrades tier
    wh_res = client.post(wh_path, content=raw_body, headers=wh_headers)
    assert wh_res.status_code == 200
    assert wh_res.json()["transaction_status"] == "settled"
    assert wh_res.json()["user_tier"] == "pro"

    # 3. Duplicate webhook is idempotent
    dup_res = client.post(wh_path, content=raw_body, headers=wh_headers)
    assert dup_res.status_code == 200
    assert dup_res.json().get("idempotent") is True

    # User tier is now Pro
    prof_res = client.get("/api/auth/me", headers=s_headers)
    assert prof_res.status_code == 200
    assert prof_res.json()["user"]["tier"] == "pro"


def test_dsp_endpoints(client):
    # Tuner calibrate
    tuner_res = client.post("/api/audio/tuner-calibrate", json={"noise_floor_db": -48.0})
    assert tuner_res.status_code == 200
    assert tuner_res.json()["status"] == "calibrated"

    # Vocal Range & Fach classification
    vr_res = client.post("/api/vocal-range/test", json={"lowest_note": "C3", "highest_note": "A4"})
    assert vr_res.status_code == 200
    assert vr_res.json()["voice_type"] == "Tenore Lirico"
    assert vr_res.json()["range_semitones"] == 21.0
