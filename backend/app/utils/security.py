import os
import hashlib
import binascii

try:
    import bcrypt
    _has_bcrypt = True
except Exception:
    _has_bcrypt = False


def hash_password(password: str) -> bytes:
    """Return a hashed password. Uses bcrypt if available, otherwise PBKDF2-HMAC-SHA256 as a fallback for tests."""
    if _has_bcrypt:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100_000)
    return salt + dk


def check_password(password: str, hashed: bytes) -> bool:
    """Verify a password against a hashed value."""
    if _has_bcrypt:
        return bcrypt.checkpw(password.encode('utf-8'), hashed)
    salt = hashed[:16]
    dk = hashed[16:]
    newdk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100_000)
    return binascii.hexlify(newdk) == binascii.hexlify(dk)
