"""Small dependency-free password and signed-token helpers for the academic MVP."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.services.platform_store import platform_store

SECRET=os.getenv("SENTINELX_SECRET_KEY","").encode()
if len(SECRET)<32:
    # Development fallback only. Set a random 32+ byte secret in .env for persistent deployments.
    SECRET=hashlib.sha256((os.getenv("SENTINELX_SECRET_KEY","sentinelx-local-development-only-change-me")).encode()).digest()
bearer=HTTPBearer(auto_error=False)


def hash_password(password):
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,310000)
    return "pbkdf2_sha256$310000$"+base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(digest).decode()


def verify_password(password, encoded):
    try:
        scheme, rounds, salt, expected=encoded.split("$")
        if scheme!="pbkdf2_sha256":return False
        actual=hashlib.pbkdf2_hmac("sha256",password.encode(),base64.urlsafe_b64decode(salt),int(rounds))
        return hmac.compare_digest(actual,base64.urlsafe_b64decode(expected))
    except Exception:return False


def issue_token(user):
    payload={"sub":user["id"],"role":user["role"],"exp":int(time.time())+8*60*60}
    raw=base64.urlsafe_b64encode(json.dumps(payload,separators=(",",":")).encode()).rstrip(b"=")
    sig=hmac.new(SECRET,raw,hashlib.sha256).digest()
    return raw.decode()+"."+base64.urlsafe_b64encode(sig).rstrip(b"=").decode()


def current_user(credentials: HTTPAuthorizationCredentials=Depends(bearer)):
    if credentials is None:raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer"})
    try:
        raw,signature=credentials.credentials.split(".")
        expected=base64.urlsafe_b64encode(hmac.new(SECRET,raw.encode(),hashlib.sha256).digest()).rstrip(b"=").decode()
        if not hmac.compare_digest(signature,expected):raise ValueError()
        payload=json.loads(base64.urlsafe_b64decode(raw+"="*(-len(raw)%4)))
        if payload["exp"]<time.time():raise ValueError()
        user=platform_store.get_user(payload["sub"])
        if not user or not user["is_active"]:raise ValueError()
        return user
    except Exception:raise HTTPException(401,"Invalid or expired access token",headers={"WWW-Authenticate":"Bearer"})


def require_roles(*roles):
    def dependency(user=Depends(current_user)):
        if user["role"] not in roles:raise HTTPException(403,"Insufficient role")
        return user
    return dependency
