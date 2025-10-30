from app.utils.security import hash_password, check_password
from app.utils.jwt_utils import create_jwt, decode_jwt


def test_password_hash_check():
    pw = 'S3cret!'
    h = hash_password(pw)
    assert check_password(pw, h)


def test_jwt_roundtrip():
    token = create_jwt({'user_id': '123', 'display_id': 'tester'}, expires_minutes=1)
    payload = decode_jwt(token)
    assert payload is not None
    assert payload.get('display_id') == 'tester'
