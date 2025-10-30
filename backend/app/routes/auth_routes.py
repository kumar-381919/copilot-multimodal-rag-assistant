from flask import Blueprint, request, jsonify, current_app, Response, stream_with_context
import os
import importlib.util
from flask import make_response
from app.models.user_model import create_user, find_by_display_id
from app.models import user_model
from app.utils.security import hash_password, check_password
from app.utils.jwt_utils import create_jwt, decode_jwt
from app.utils.sanitizer import sanitize_input
from app.utils.content_filter import is_safe
import re
from app.utils.auth_utils import get_user_from_request
from app.models import session_model

bp = Blueprint('auth', __name__)


def _validate_signup(data):
    # Basic presence checks
    required = ['display_id', 'first_name', 'last_name', 'password']
    for r in required:
        if not data.get(r):
            return False, f'missing {r}'

    # sanitize inputs
    display = sanitize_input(data.get('display_id', ''))
    first = sanitize_input(data.get('first_name', ''))
    last = sanitize_input(data.get('last_name', ''))
    pwd = data.get('password', '')

    # enforce reasonable display_id pattern (letters, numbers, - and _)
    if not re.match(r'^[A-Za-z0-9_\-]{3,30}$', display):
        return False, 'display_id must be 3-30 chars, letters/numbers/-/_ only'

    # check password strength (minimum length)
    if len(pwd) < 6:
        return False, 'password must be at least 6 characters'

    # simple content filtering to avoid sensitive tokens or dangerous words
    if not is_safe(display) or not is_safe(first) or not is_safe(last):
        return False, 'provided values contain forbidden content'

    return True, None


@bp.route('/signup', methods=['POST'])
def signup():
    # Use get_json(silent=True) to avoid 415 errors on GET requests
    try:
        data = request.get_json(silent=True) or {}
    except Exception:
        data = {}
    ok, err = _validate_signup(data)
    if not ok:
        return jsonify({'ok': False, 'error': err}), 400

    # sanitize display id to ensure consistent matching
    display = sanitize_input(data.get('display_id', ''))
    existing = find_by_display_id(display)
    if existing:
        # If the existing account has the same password, treat signup as idempotent
        # and return success with a token (useful in local dev where DB may persist tests).
        if check_password(data['password'], existing.get('password_hash')):
            token = create_jwt({'user_id': str(existing.get('_id') or existing.get('display_id')), 'display_id': existing.get('display_id')})
            resp = make_response(jsonify({'ok': True, 'token': token}), 200)
            resp.set_cookie('access_token', token, httponly=True, samesite='Lax')
            return resp
        return jsonify({'ok': False, 'error': 'display_id already taken'}), 409

    pw_hash = hash_password(data['password'])
    user = create_user(display, data['first_name'], data['last_name'], pw_hash)

    token = create_jwt({'user_id': str(user['_id']), 'display_id': user['display_id']})
    # set httpOnly cookie
    resp = make_response(jsonify({'ok': True, 'token': token}), 201)
    resp.set_cookie('access_token', token, httponly=True, samesite='Lax')
    return resp


@bp.route('/signin', methods=['POST'])
def signin():
    data = request.json or {}
    display = sanitize_input(data.get('display_id') or '')
    password = data.get('password')
    if not display or not password:
        return jsonify({'ok': False, 'error': 'missing credentials'}), 400

    user = find_by_display_id(display)
    if not user:
        return jsonify({'ok': False, 'error': 'invalid credentials'}), 401

    if not check_password(password, user['password_hash']):
        return jsonify({'ok': False, 'error': 'invalid credentials'}), 401

    token = create_jwt({'user_id': str(user['_id']), 'display_id': user['display_id']})
    resp = make_response(jsonify({'ok': True, 'token': token}), 200)
    resp.set_cookie('access_token', token, httponly=True, samesite='Lax')
    return resp


@bp.route('/me', methods=['GET'])
def me():
    # Try Authorization header first, then cookie
    auth = request.headers.get('Authorization', '')
    token = None
    if auth.startswith('Bearer '):
        token = auth.split(' ', 1)[1]
    else:
        token = request.cookies.get('access_token')

    payload = decode_jwt(token) if token else None
    if payload:
        return jsonify({'ok': True, 'user': {'user_id': payload.get('user_id'), 'display_id': payload.get('display_id'), 'first_name': payload.get('first_name'), 'last_name': payload.get('last_name')}})
    return jsonify({'ok': False, 'error': 'unauthorized'}), 401


@bp.route('/me', methods=['PUT'])
def update_me():
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401
    token = auth.split(' ', 1)[1]
    payload = decode_jwt(token)
    if not payload:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401

    data = request.json or {}
    # Only allow updating a small set of fields
    updatable = {}
    if 'display_id' in data:
        updatable['display_id'] = data['display_id']
    if 'first_name' in data:
        updatable['first_name'] = data['first_name']
    if 'last_name' in data:
        updatable['last_name'] = data['last_name']

    if not updatable:
        return jsonify({'ok': False, 'error': 'no fields to update'}), 400

    # Try update by user_id (persistent store) then fallback to display_id (in-memory)
    try:
        user_id = payload.get('user_id')
        if user_id and hasattr(user_model, 'update_user_by_id'):
            ok = user_model.update_user_by_id(user_id, updatable)
            if ok:
                return jsonify({'ok': True})
    except Exception:
        pass

    try:
        display = payload.get('display_id')
        if display and hasattr(user_model, 'update_user_by_display_id'):
            ok = user_model.update_user_by_display_id(display, updatable)
            if ok:
                return jsonify({'ok': True})
            return jsonify({'ok': False, 'error': 'user not found'}), 404
    except Exception:
        return jsonify({'ok': False, 'error': 'update failed'}), 500


@bp.route('/signout', methods=['POST'])
def signout():
    resp = make_response(jsonify({'ok': True}))
    resp.set_cookie('access_token', '', expires=0)
    return resp


@bp.route('/info', methods=['GET'])
def info():
    # Return non-sensitive info about configuration to help debugging
    try:
        from app.services.llm_service import LLMService
        ls = LLMService()
        mode = getattr(ls, '_mode', 'unknown')
        # also report whether SDKs/packages are present
        sdk_openai = importlib.util.find_spec('openai') is not None
        sdk_azure = importlib.util.find_spec('azure.ai.openai') is not None
    except Exception:
        # If anything goes wrong creating LLMService, ensure the response
        # still returns booleans for SDK presence instead of raising
        mode = 'error'
        # initialize sdk flags in case they are referenced below
        try:
            sdk_openai = importlib.util.find_spec('openai') is not None
        except Exception:
            sdk_openai = False
        try:
            sdk_azure = importlib.util.find_spec('azure.ai.openai') is not None
        except Exception:
            sdk_azure = False

    return jsonify({
        'ok': True,
        'llm_mode': mode,
        'sdk': {
            'openai_installed': bool(sdk_openai),
            'azure_sdk_installed': bool(sdk_azure),
        },
        'capabilities': {
            'can_use_azure_rest': bool(os.getenv('AZURE_OPENAI_ENDPOINT') and os.getenv('AZURE_OPENAI_KEY') and os.getenv('AZURE_OPENAI_CHAT_DEPLOYMENT') and importlib.util.find_spec('requests')),
        },
        'env': {
            'has_openai_key': bool(os.getenv('OPENAI_API_KEY')),
            'has_azure_key': bool(os.getenv('AZURE_OPENAI_KEY')),
            'has_azure_endpoint': bool(os.getenv('AZURE_OPENAI_ENDPOINT')),
            'has_chat_deploy': bool(os.getenv('AZURE_OPENAI_CHAT_DEPLOYMENT')),
        }
    })


@bp.route('/sessions', methods=['GET', 'POST'])
def sessions():
    # expose session listing/creation at /api/auth/sessions for the frontend
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401
    if request.method == 'GET':
        try:
            items = session_model.get_sessions_for_user(user.get('user_id'))
            def _map(s):
                return {'_id': str(s.get('_id')), 'name': s.get('name'), 'created_at': str(s.get('created_at')), 'updated_at': str(s.get('updated_at'))}
            return jsonify({'ok': True, 'sessions': [_map(s) for s in items]})
        except Exception:
            return jsonify({'ok': True, 'sessions': []})
    else:
        data = request.json or {}
        name = data.get('name')
        try:
            sess = session_model.create_session(user.get('user_id'), name=name)
            return jsonify({'ok': True, 'session': {'_id': str(sess.get('_id')), 'name': sess.get('name'), 'created_at': str(sess.get('created_at'))}}), 201
        except Exception:
            return jsonify({'ok': False, 'error': 'create failed'}), 500


@bp.route('/sessions/<session_id>/messages', methods=['GET'])
def sessions_messages(session_id):
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401
    try:
        sess = session_model.get_session(session_id)
        if not sess:
            return jsonify({'ok': False, 'error': 'not found'}), 404
        if str(sess.get('user_id')) != str(user.get('user_id')):
            return jsonify({'ok': False, 'error': 'forbidden'}), 403
        return jsonify({'ok': True, 'messages': sess.get('messages', [])})
    except Exception:
        return jsonify({'ok': False, 'error': 'failed'}), 500


@bp.route('/debug/llm-test', methods=['GET', 'POST'])
def debug_llm_test():
    """Run a short test prompt against the configured LLM provider and
    return diagnostics plus the model text. POST with JSON {"prompt":"..."}
    will run that prompt; GET runs a default prompt.
    """

    # Decide prompt source: POST JSON or GET query param
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        prompt = data.get('prompt') or 'Say hello and identify yourself briefly.'
    else:
        prompt = request.args.get('prompt') or 'Say hello and identify yourself briefly.'

    # Safely probe for installed modules
    def _has_spec_safe(name):
        try:
            return importlib.util.find_spec(name) is not None
        except Exception:
            return False

    has_openai = _has_spec_safe('openai')
    has_azure = _has_spec_safe('azure.ai.openai')
    has_requests = _has_spec_safe('requests')

    # Import LLMService and run the prompt, returning rich diagnostics.
    try:
        from app.services.llm_service import LLMService
    except Exception as e:
        return jsonify({'ok': False, 'error': 'LLMService import failed', 'details': str(e)[:800], 'openai_installed': has_openai, 'azure_sdk_installed': has_azure, 'has_requests': has_requests}), 200

    try:
        try:
            ls = LLMService()
        except Exception as e_init:
            return jsonify({'ok': False, 'error': 'LLMService init failed', 'details': str(e_init)[:800], 'openai_installed': has_openai, 'azure_sdk_installed': has_azure, 'has_requests': has_requests}), 200

        mode = getattr(ls, '_mode', 'unknown')
        msgs = [
            {'role': 'system', 'content': 'You are a helpful assistant.'},
            {'role': 'user', 'content': prompt}
        ]
        chunks = []
        full = ''
        for c in ls.chat(msgs):
            if isinstance(c, str) and c.startswith('__ERROR__'):
                chunks.append(c)
                return jsonify({'ok': False, 'llm_mode': mode, 'chunks': chunks, 'error': c, 'openai_installed': has_openai, 'azure_sdk_installed': has_azure, 'has_requests': has_requests}), 200
            chunks.append(c)
            full += c

        info = {
            'ok': True,
            'llm_mode': mode,
            'openai_installed': has_openai,
            'azure_sdk_installed': has_azure,
            'has_requests': has_requests,
            'response_text': full,
            'chunks': chunks,
        }
        try:
            info['openai_client_version'] = getattr(ls, 'openai_client_version', None)
        except Exception:
            pass
        return jsonify(info), 200
    except Exception as e:
        return jsonify({'ok': False, 'error': 'debug endpoint failed', 'details': str(e)[:800]}), 500


@bp.route('/debug/stream', methods=['GET', 'POST'])
def debug_stream():
        """Stream LLM output as SSE for quick streaming diagnostics.
        POST JSON {"prompt":"..."} or GET ?prompt=...
        """
        if request.method == 'POST':
                data = request.get_json(silent=True) or {}
                prompt = data.get('prompt') or 'Stream test: say something short.'
        else:
                prompt = request.args.get('prompt') or 'Stream test: say something short.'

        try:
                from app.services.llm_service import LLMService
                ls = LLMService()
        except Exception as e:
                return jsonify({'ok': False, 'error': 'LLMService init failed', 'details': str(e)[:800]}), 200

        def generate():
                msgs = [
                        {'role': 'system', 'content': 'You are a helpful assistant.'},
                        {'role': 'user', 'content': prompt}
                ]
                for c in ls.chat(msgs):
                        # forward __ERROR__ chunks immediately
                        yield f'data: {c}\n\n'

        return Response(stream_with_context(generate()), mimetype='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@bp.route('/debug/stream-client', methods=['GET'])
def debug_stream_client():
        # A tiny HTML page that performs a streaming POST to /api/auth/debug/stream
            # Use EventSource (SSE) in the browser for more reliable streaming in many setups
            html = '''
    <!doctype html>
    <html><head><meta charset="utf-8"><title>Stream Debug Client</title></head><body>
    <h3>Stream Debug Client (SSE)</h3>
    <div>
        <label>Prompt: <input id="prompt" value="Say hello in a few words" style="width:60%"></label>
        <button id="go">Start Stream (EventSource)</button>
    </div>
    <pre id="out" style="white-space:pre-wrap;border:1px solid #ddd;padding:8px;height:300px;overflow:auto"></pre>
    <script>
    document.getElementById('go').addEventListener('click', ()=>{
        const out = document.getElementById('out'); out.textContent='';
        const p = encodeURIComponent(document.getElementById('prompt').value || '');
        // Construct SSE URL using GET so EventSource can connect
        const url = '/api/auth/debug/stream' + (p ? '?prompt=' + p : '');
        const es = new EventSource(url);
        es.onmessage = function(e){
            // e.data contains each chunk yielded by the server
            out.textContent += e.data;
        };
        es.onerror = function(ev){ out.textContent += '\n[ERROR] connection closed or failed'; es.close(); };
    });
    </script>
    </body></html>
    '''
            return html
