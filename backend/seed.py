import logging
from sqlalchemy.orm import Session
from config import IS_PRODUCTION, SUPERADMIN_EMAIL, SUPERADMIN_PASSWORD
from models import User, VocalProfile, GlobalSystemConfig
from security import hash_password

logger = logging.getLogger("vocalsense.seed")


def seed_database(db: Session):
    # 1. Global System Config
    cfg = db.query(GlobalSystemConfig).first()
    if not cfg:
        cfg = GlobalSystemConfig(
            pitch_tolerance_cents=20.0,
            free_tier_duration_limit=60.0,
            free_tier_daily_drills=5,
            fft_window_size=2048,
            hop_size=512,
            dsp_algorithm="YIN_v2.4",
        )
        db.add(cfg)
        db.commit()

    # 2. Bootstrap Superadmin ONLY if no admin exists yet
    has_admin = (
        db.query(User)
        .filter(User.role.in_(["SUPERADMIN", "ADMIN"]))
        .first()
    )
    if not has_admin:
        if IS_PRODUCTION:
            if not SUPERADMIN_EMAIL or not SUPERADMIN_PASSWORD:
                logger.warning(
                    "ENVIRONMENT=production tanpa SUPERADMIN_EMAIL/SUPERADMIN_PASSWORD: "
                    "lewati pembuatan akun admin default demi keamanan."
                )
                return
            admin_email = SUPERADMIN_EMAIL
            admin_pass = SUPERADMIN_PASSWORD
        else:
            admin_email = SUPERADMIN_EMAIL or "admin@vocalsense.ai"
            admin_pass = SUPERADMIN_PASSWORD or "AdminSecret2026!"

        admin_user = User(
            name="Super Administrator",
            email=admin_email,
            password_hash=hash_password(admin_pass),
            role="SUPERADMIN",
            tier="premium",
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)

        admin_prof = VocalProfile(
            user_id=admin_user.id,
            lowest_note="C2",
            highest_note="C6",
            vocal_range_semitones=48.0,
            voice_type="Konservatori Master",
            stability_score=99.5,
        )
        db.add(admin_prof)
        db.commit()
