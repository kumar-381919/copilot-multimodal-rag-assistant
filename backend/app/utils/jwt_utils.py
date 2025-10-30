import os
from datetime import datetime, timedelta, timezone

try:
    import jwt
    _has_jwt = True
except Exception:
    _has_jwt = False

SECRET = os.getenv('SECRET_KEY', 'dev')


def create_jwt(payload: dict, expires_minutes: int = 60) -> str:
    if _has_jwt:
        to_encode = payload.copy()
        to_encode.update({'exp': datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)})
        token = jwt.encode(to_encode, SECRET, algorithm='HS256')
        # pyjwt returns str in newer versions; ensure str
        return token if isinstance(token, str) else token.decode('utf-8')
    # Fallback: return a naive token (not secure) for tests
    return f"TESTTOKEN:{payload.get('user_id')}:{payload.get('display_id')}"


def decode_jwt(token: str) -> dict:
    if _has_jwt:
        try:
            return jwt.decode(token, SECRET, algorithms=['HS256'])
        except Exception:
            return None
    # Fallback parsing for naive test token
    if token and token.startswith('TESTTOKEN:'):
        parts = token.split(':')
        return {'user_id': parts[1], 'display_id': parts[2] if len(parts) > 2 else None}
    return None
