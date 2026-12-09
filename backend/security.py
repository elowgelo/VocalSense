import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, List
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
from database import get_db
from models import User, RefreshToken

# Work factor 12+
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)
http_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int, role: str, tier: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "role": role,
        "tier": tier,
        "iss": "vocalsense-ai",
        "aud": "vocalsense-users",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(db: Session, user_id: int) -> str:
    token_str = f"vs_rt_{uuid.uuid4().hex}_{uuid.uuid4().hex}"
    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    rf = RefreshToken(
        user_id=user_id,
        token=token_str,
        expires_at=expires_at,
        revoked=False,
    )
    db.add(rf)
    db.commit()
    return token_str


def verify_refresh_token(db: Session, token_str: str) -> RefreshToken:
    rf = db.query(RefreshToken).filter(
        RefreshToken.token == token_str,
        RefreshToken.revoked == False,
    ).first()
    if not rf:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token tidak valid atau telah dicabut",
        )
    if rf.expires_at < datetime.now(timezone.utc):
        rf.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token telah kedaluwarsa",
        )
    return rf


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer="vocalsense-ai",
            audience="vocalsense-users",
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid atau kedaluwarsa",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Autentikasi diperlukan. Silakan login kembali.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = None
    if auth and auth.credentials:
        token = auth.credentials
    elif authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]

    if not token:
        raise credentials_exc

    payload = decode_access_token(token)
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise credentials_exc

    try:
        user_id = int(user_id_str)
    except ValueError:
        raise credentials_exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exc

    if (user.tier or "free").lower() != "free" and user.tier_expires_at is not None:
        exp = user.tier_expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            user.tier = "free"
            user.tier_expires_at = None
            db.commit()

    if user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ACCOUNT_SUSPENDED: Akun Anda telah ditangguhkan oleh Administrator.",
        )

    return user


def get_optional_user(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    try:
        return get_current_user(auth=auth, authorization=authorization, db=db)
    except HTTPException:
        return None



def require_role(allowed_roles: List[str]):
    def role_checker(user: User = Depends(get_current_user)) -> User:
        user_role = (user.role or "").upper()
        # Map "ADMIN" or "SUPERADMIN"
        norm_allowed = [r.upper() for r in allowed_roles]
        if "SUPERADMIN" in norm_allowed and "ADMIN" not in norm_allowed:
            norm_allowed.append("ADMIN")
        if user_role not in norm_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Akses ditolak: role '{user.role}' tidak memiliki izin yang cukup.",
            )
        return user
    return role_checker


require_superadmin = require_role(["SUPERADMIN"])
