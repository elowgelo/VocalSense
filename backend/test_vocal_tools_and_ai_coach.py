import os
import sys
import uuid
import json
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, get_db
import models
from models import User, VocalProfile, Report, AiPracticePlan, AuditLog
from security import hash_password, create_access_token
from main import app
from routers.ai_coach import call_gemini_curriculum

TEST_DB_URL = "sqlite:///./test_vocal_tools.db"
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
    if os.path.exists("./test_vocal_tools.db"):
        try:
            os.remove("./test_vocal_tools.db")
        except Exception:
            pass


@pytest.fixture
def client():
    return TestClient(app)


def create_test_user(db, email_prefix="vocal"):
    email = f"{email_prefix}_{uuid.uuid4().hex[:6]}@example.com"
    user = User(
        name="Vocalist Test",
        email=email,
        password_hash=hash_password("Password123!"),
        role="SINGER",
        tier="pro",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    profile = VocalProfile(
        user_id=user.id,
        lowest_note="C3",
        highest_note="C4",
        vocal_range_semitones=12.0,
        voice_type="Tenor",
        stability_score=75.0,
    )
    db.add(profile)
    db.commit()

    token = create_access_token(user.id, user.role, user.tier)
    return user, token


def test_range_finder_profile_sync_and_semitones(client):
    """
    Verify PUT /api/user/profile correctly updates lowest_note, highest_note, voice_type,
    and supports vocal_range / vocal_type aliases, recomputing semitones.
    """
    db = TestingSessionLocal()
    try:
        user, token = create_test_user(db, "rf_sync")
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # 1. Standard schema keys: lowest_note, highest_note, voice_type
    resp = client.put("/api/user/profile", headers=headers, json={
        "lowest_note": "C3",
        "highest_note": "A4",
        "voice_type": "Tenor Lirico",
    })
    assert resp.status_code == 200
    data = resp.json()["profile"]
    assert data["lowest_note"] == "C3"
    assert data["highest_note"] == "A4"
    assert data["voice_type"] == "Tenor Lirico"
    # C3 (48) to A4 (69) = 21 semitones
    assert data["vocal_range_semitones"] == 21.0

    # 2. Aliases used by frontend RangeFinder: vocal_range and vocal_type
    resp_alias = client.put("/api/user/profile", headers=headers, json={
        "vocal_range": "E3 - G4",
        "vocal_type": "Baritone",
    })
    assert resp_alias.status_code == 200
    data_alias = resp_alias.json()["profile"]
    assert data_alias["lowest_note"] == "E3"
    assert data_alias["highest_note"] == "G4"
    assert data_alias["voice_type"] == "Baritone"
    # E3 (52) to G4 (67) = 15 semitones
    assert data_alias["vocal_range_semitones"] == 15.0


def test_streak_reward_xp_synchronization(client):
    """
    Verify claiming streak rewards updates user profile XP consistently
    across /analytics/streak/claim and /user/profile.
    """
    db = TestingSessionLocal()
    try:
        user, token = create_test_user(db, "streak_xp")
        # Add a sample report so streak has baseline
        rep = Report(
            user_id=user.id,
            song_title="Practice Run",
            overall_score=82.0,
            pitch_accuracy=84.0,
            stability=80.0,
        )
        db.add(rep)
        db.commit()
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # Claim streak reward
    claim_resp = client.post("/api/analytics/streak/claim", headers=headers)
    assert claim_resp.status_code == 200
    claim_data = claim_resp.json()
    assert claim_data["claimed_today"] is True
    assert claim_data["total_xp"] > 0

    # Check /user/profile: stats.total_xp must include claimed streak XP
    prof_resp = client.get("/api/user/profile", headers=headers)
    assert prof_resp.status_code == 200
    prof_data = prof_resp.json()
    assert prof_data["stats"]["total_xp"] > 0
    assert prof_data["stats"]["total_sessions"] >= 1


def test_call_gemini_curriculum_direct_honest_fallback():
    """
    Unit test call_gemini_curriculum directly:
    When Gemini API returns 403 or network error, it must honestly return
    is_ai_generated=False and rule engine label.
    """
    mock_resp = MagicMock()
    mock_resp.status_code = 403
    mock_resp.text = "Permission denied"

    with patch("httpx.Client.post", return_value=mock_resp):
        syllabus, is_ai, engine_name = call_gemini_curriculum(
            api_key="bad_key",
            profile_data={"lowest_note": "C3", "highest_note": "A4"},
            reports_data=[],
            duration_days=14,
            target_weakness="Pitch Accuracy",
        )
        assert len(syllabus) == 14
        assert is_ai is False
        assert "Rule Engine" in engine_name or "Fallback" in engine_name


def test_ai_coach_curriculum_endpoint_reporting(client):
    """
    Verify /api/ai-coach/generate-curriculum reports honest status.
    """
    db = TestingSessionLocal()
    try:
        user, token = create_test_user(db, "ai_honesty")
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # When Gemini fails and rule engine is used:
    fallback_res = ([{"day": i, "focus": f"Day {i}", "exercise": "Ex", "duration_minutes": 10, "status": "ready" if i == 1 else "pending"} for i in range(1, 15)], False, "Bio-Acoustic Rule Engine (Offline Fallback)")
    with patch("routers.ai_coach.call_gemini_curriculum", return_value=fallback_res):
        gen_resp = client.post("/api/ai-coach/generate-curriculum", headers=headers, json={
            "duration_days": 14,
            "target_weakness": "Stabilitas Intonasi Laring",
        })
        assert gen_resp.status_code == 200
        data = gen_resp.json()
        assert data["duration_days"] == 14
        assert len(data["syllabus"]) == 14
        assert data["is_ai_generated"] is False
        assert "Rule Engine" in data["ai_engine"]


def test_ai_coach_complete_day_fr_019(client):
    """
    Verify POST /api/ai-coach/complete-day:
    - Marks day N as 'completed'
    - Unlocks day N+1 as 'ready'
    - Persists in DB and logs audit trail
    """
    db = TestingSessionLocal()
    try:
        user, token = create_test_user(db, "complete_day")
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # Generate initial plan using mock
    mock_plan = ([{"day": i, "focus": f"Day {i}", "exercise": "Ex", "duration_minutes": 10, "status": "ready" if i == 1 else "pending"} for i in range(1, 15)], False, "Bio-Acoustic Rule Engine")
    with patch("routers.ai_coach.call_gemini_curriculum", return_value=mock_plan):
        gen_resp = client.post("/api/ai-coach/generate-curriculum", headers=headers, json={"duration_days": 14})
        assert gen_resp.status_code == 200
        plan_id = gen_resp.json()["id"]

    # Initial state: Day 1 ready, Day 2 pending
    plan_resp = client.get("/api/ai-coach/active-plan", headers=headers)
    syllabus = plan_resp.json()["plan"]["syllabus"]
    assert syllabus[0]["status"] == "ready"
    assert syllabus[1]["status"] == "pending"

    # Complete Day 1
    complete_resp = client.post("/api/ai-coach/complete-day", headers=headers, json={
        "day": 1,
        "plan_id": plan_id,
    })
    assert complete_resp.status_code == 200
    res_data = complete_resp.json()
    assert res_data["status"] == "ok"
    updated_syllabus = res_data["plan"]["syllabus"]

    # Day 1 is now completed, Day 2 is unlocked (ready)
    assert updated_syllabus[0]["status"] == "completed"
    assert updated_syllabus[1]["status"] == "ready"
    assert updated_syllabus[2]["status"] == "pending"

    # Audit log entry must exist
    db = TestingSessionLocal()
    try:
        audit = db.query(AuditLog).filter(
            AuditLog.actor_id == user.id,
            AuditLog.action == "COMPLETE_CURRICULUM_DAY",
        ).first()
        assert audit is not None
        assert "Hari ke-1" in audit.reason
    finally:
        db.close()


def test_comparison_delta_ordering(client):
    """
    Verify compare endpoint returns delta as (session_b - session_a).
    """
    db = TestingSessionLocal()
    try:
        user, token = create_test_user(db, "compare_order")
        # Older session A (Baseline): score 70
        rep_a = Report(
            user_id=user.id,
            song_title="Old Baseline",
            overall_score=70.0,
            pitch_accuracy=72.0,
            stability=68.0,
        )
        db.add(rep_a)
        db.commit()
        db.refresh(rep_a)

        # Newer session B (Evaluasi): score 88
        rep_b = Report(
            user_id=user.id,
            song_title="New Evaluation",
            overall_score=88.0,
            pitch_accuracy=90.0,
            stability=85.0,
        )
        db.add(rep_b)
        db.commit()
        db.refresh(rep_b)

        id_a, id_b = rep_a.id, rep_b.id
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # Compare Baseline A vs Evaluasi B using GET
    resp_get = client.get(f"/api/reports/compare?a={id_a}&b={id_b}", headers=headers)
    assert resp_get.status_code == 200
    data_get = resp_get.json()
    # Improvement: 88 - 70 = +18.0
    assert data_get["delta"]["overall_score"] == 18.0
    assert data_get["delta"]["pitch_accuracy"] == 18.0
    assert data_get["delta"]["stability"] == 17.0

    # Compare Baseline A vs Evaluasi B using POST
    resp_post = client.post("/api/reports/compare", headers=headers, json={
        "session_id_a": id_a,
        "session_id_b": id_b,
    })
    assert resp_post.status_code == 200
    data_post = resp_post.json()
    assert data_post["delta"]["overall_score"] == 18.0


def test_free_tier_ai_coach_restricted(client):
    """Verify Free Tier users cannot abuse AI Coach (curriculum & chat return 403)."""
    db = TestingSessionLocal()
    try:
        user = User(
            name="Free Tier User",
            email=f"free_ai_{uuid.uuid4().hex[:6]}@example.com",
            password_hash=hash_password("Password123!"),
            role="SINGER",
            tier="free",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, user.role, user.tier)
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    # Free user attempting curriculum generation
    gen_resp = client.post("/api/ai-coach/generate-curriculum", headers=headers, json={})
    assert gen_resp.status_code == 403
    assert "TIER_FEATURE_RESTRICTED" in gen_resp.json()["detail"]

    # Free user attempting chat
    chat_resp = client.post("/api/ai-coach/chat", headers=headers, json={"message": "Halo AI"})
    assert chat_resp.status_code == 403
    assert "TIER_FEATURE_RESTRICTED" in chat_resp.json()["detail"]

