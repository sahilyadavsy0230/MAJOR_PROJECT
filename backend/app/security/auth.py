from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from backend.app.config import settings
from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def validate_password_strength(password: str) -> None:
    """Enforce strong password policy and prevent silent bcrypt 72-byte truncation."""
    p = (password or "").strip()
    if len(p) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")
    if len(p.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="Password must not exceed 72 bytes.")
    if not any(ch.isalpha() for ch in p) or not any(ch.isdigit() for ch in p):
        raise HTTPException(status_code=400, detail="Password must contain at least one letter and one number.")

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def create_password_reset_token(email: str, expires_delta: timedelta | None = None, pwd_fingerprint: Optional[str] = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    to_encode = {"sub": email, "type": "password_reset", "exp": expire}
    if pwd_fingerprint:
        to_encode["pwh"] = pwd_fingerprint
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def verify_password_reset_token(token: str, return_payload: bool = False):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "password_reset":
            return None
        email: str = payload.get("sub")
        if return_payload:
            return payload
        return email
    except JWTError:
        return None

from sqlalchemy import or_

def get_current_user(
    request: Request,
    header_token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    actual_token = header_token or request.cookies.get("token")
    if not actual_token:
        raise credentials_exception
    try:
        payload = jwt.decode(actual_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        sub: str = str(payload.get("sub", "")).strip()
        user_id = payload.get("user_id")
        if not sub and not user_id:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = None
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
    if not user and sub:
        # Check if sub is user.id
        if sub.isdigit() and len(sub) <= 8:
            user = db.query(User).filter(User.id == int(sub)).first()
        if not user:
            # Check phone or email
            clean_sub = sub.replace(" ", "").replace("-", "")
            user = db.query(User).filter(
                or_(
                    User.email == sub,
                    User.phone == clean_sub,
                    User.phone == clean_sub.lstrip("+91"),
                    User.phone == f"+91{clean_sub.lstrip('+91')}"
                )
            ).first()

    if user is None:
        raise credentials_exception
    if payload.get("tv") is None or payload.get("tv") != getattr(user, "token_version", 1):
        raise credentials_exception
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
