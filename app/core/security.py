"""Argon2 password hashing, JWT helpers, SHA-256 token hashing y TOTP 2FA."""

from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def get_password_hash(password: str) -> str:
    """Devuelve el hash Argon2 de una contraseña."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica una contraseña contra su hash Argon2."""
    return pwd_context.verify(plain_password, hashed_password)


def hash_token(token: str) -> str:
    """Devuelve el digest SHA-256 hexadecimal de un token para almacenar sesión."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Genera un JWT firmado con expiración."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    """Decodifica y valida un JWT; retorna None si es inválido o expirado."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def generate_totp(secret: str, for_time: Optional[int] = None, step: int = 30) -> str:
    """Calcula un código TOTP de 6 dígitos (RFC 6238) a partir de un secreto Base32."""
    padded = secret.strip().upper()
    missing = len(padded) % 8
    if missing:
        padded += "=" * (8 - missing)
    key = base64.b32decode(padded)
    counter = int((for_time if for_time is not None else time.time()) // step)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code:06d}"


def verify_totp(secret: Optional[str], token: str, window: int = 1) -> bool:
    """Verifica un código TOTP dentro de una ventana de ±window pasos de 30s."""
    if not secret or not token or not token.isdigit() or len(token) != 6:
        return False
    now = int(time.time())
    for delta in range(-window, window + 1):
        expected = generate_totp(secret, for_time=now + delta * 30)
        if hmac.compare_digest(expected, token):
            return True
    return False
