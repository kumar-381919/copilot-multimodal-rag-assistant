from flask import request
from app.utils.jwt_utils import decode_jwt


def get_user_from_request():
    # Prefer Authorization header, then httpOnly cookie fallback
    auth = request.headers.get('Authorization', '')
    token = None
    if auth and auth.startswith('Bearer '):
        token = auth.split(' ', 1)[1]
    else:
        # httpOnly cookie set by server during signin/signup
        token = request.cookies.get('access_token')

    if not token:
        # As a last resort, support access_token query param for debugging
        token = request.args.get('access_token')

    if not token:
        return None

    payload = decode_jwt(token)
    return payload
