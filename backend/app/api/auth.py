import hashlib
import secrets
import time
import os
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.auth import User, LoginSession
from app.services.security import reserve_attempt, AuthLimit
from app.services.account_service import remove_account, recreation_key

router = APIRouter(prefix="/api/auth")
COOKIE = "ig_session"
ORIGIN = os.getenv("IG_FRONTEND_ORIGIN", "http://localhost:5173")
SECURE = os.getenv("IG_SECURE_COOKIE", "0") == "1"
TTL = 86400
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex(32))

class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        value = value.strip().casefold()
        if value.count("@") != 1 or any(c.isspace() for c in value) or not all(value.split("@")):
            raise ValueError("Invalid email")
        return value

def csrf(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.get("origin") != ORIGIN or request.headers.get("x-ig-csrf") != "1":
            raise HTTPException(403, "Request origin rejected")

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def require_user(request: Request, db: Session = Depends(get_db)):
    csrf(request)
    token = request.cookies.get(COOKIE, "")
    session = db.get(LoginSession, digest(token)) if token else None
    if not session or session.expires <= int(time.time()):
        raise HTTPException(401, "Sign in required")
    user = db.get(User, session.user_id)
    if not user: raise HTTPException(401, "Sign in required")
    db.info["user_id"] = user.id
    return user

def issue(db, user, request, response):
    old = request.cookies.get(COOKIE)
    if old: db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(old)))
    db.execute(delete(LoginSession).where(LoginSession.expires <= int(time.time())))
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(token_hash=digest(token), user_id=user.id, expires=int(time.time())+TTL))
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, secure=SECURE, samesite="lax", max_age=TTL, path="/")
    return {"id": user.id, "email": user.email}

@router.post("/register", status_code=201)
def register(data: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    csrf(request)
    if os.getenv("IG_ALLOW_REGISTRATION", "1") != "1":
        raise HTTPException(403, "Registration is closed")
    reserve_attempt(db.get_bind(), request, data.email, "register")
    blocked = db.get(AuthLimit, recreation_key(data.email))
    if blocked and blocked.expires > int(time.time()):
        raise HTTPException(429, "Account recreation available tomorrow (UTC)")
    user = User(email=data.email, password_hash=hasher.hash(data.password))
    db.add(user)
    try: db.flush()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, "Account cannot be created")
    return issue(db, user, request, response)

@router.post("/login")
def login(data: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    csrf(request)
    reserve_attempt(db.get_bind(), request, data.email, "login")
    user = db.scalar(select(User).where(User.email == data.email))
    try: valid = hasher.verify(user.password_hash if user else dummy, data.password)
    except VerificationError: valid = False
    if not user or not valid: raise HTTPException(401, "Invalid credentials")
    if hasher.check_needs_rehash(user.password_hash): user.password_hash = hasher.hash(data.password)
    return issue(db, user, request, response)

@router.get("/me")
def me(user: User = Depends(require_user)):
    return {"id": user.id, "email": user.email}

@router.post("/logout")
def logout(request: Request, response: Response, user: User = Depends(require_user), db: Session = Depends(get_db)):
    db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(request.cookies[COOKIE])))
    db.commit()
    response.delete_cookie(COOKIE, path="/", secure=SECURE, httponly=True, samesite="lax")
    return {"ok": True}

class DeleteAccountInput(BaseModel):
    password: str = Field(min_length=12, max_length=128)

@router.delete("/account")
def delete_account(data: DeleteAccountInput, request: Request, response: Response,
                   user: User = Depends(require_user), db: Session = Depends(get_db)):
    # Release the read transaction before reserving a separate SQLite write.
    email = user.email
    db.commit()
    reserve_attempt(db.get_bind(), request, email, "delete")
    try:
        valid = hasher.verify(user.password_hash, data.password)
    except VerificationError:
        valid = False
    if not valid:
        raise HTTPException(403, "Incorrect password")
    remove_account(db, user)
    response.delete_cookie(COOKIE, path="/", secure=SECURE, httponly=True, samesite="lax")
    return {"ok": True}
