from flask import Blueprint, request, jsonify, stream_with_context, Response
from app.services.llm_service import LLMService
from app.services.rag_service import RagService
from app.utils.rate_limiter import allow
from app.utils.sanitizer import sanitize_input
from app.utils.auth_utils import get_user_from_request
from app.models import session_model


bp = Blueprint('chat', __name__)


@bp.route('/start', methods=['POST'])
def start_chat():
    data = request.json or {}
    # Placeholder: start a new session
    return jsonify({'ok': True, 'msg': 'start chat (stub)'}), 201


@bp.route('/query', methods=['GET', 'POST'])
def query():
    # For browser/dev convenience we accept GET and show a helpful message.
    # Normal usage is POST with JSON body: {messages: [{role:'user',content:'...'}]} or {query: '...'}
    if request.method == 'GET':
        return jsonify({'ok': True, 'msg': 'POST JSON to this endpoint to start a streaming chat. Example: POST /api/chat/query with {"messages":[{"role":"user","content":"Hello"}]}'})
    data = request.json or {}
    user_messages = data.get('messages', [{'role': 'user', 'content': data.get('query', '')}])

    llm = LLMService()

    def generate():
        for chunk in llm.chat(user_messages):
            # SSE format
            yield f'data: {chunk}\n\n'

    return Response(stream_with_context(generate()), mimetype='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@bp.route('/rag/query', methods=['POST'])
def rag_query():
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401

    data = request.json or {}
    query = data.get('query', '')
    collection = data.get('collection', 'default')

    # Rate limit by IP (rudimentary)
    ip = request.remote_addr or 'anon'
    if not allow(ip, max_calls=10, window=60):
        return jsonify({'ok': False, 'error': 'rate limit exceeded'}), 429

    q = sanitize_input(query)
    # namespace collection per user
    ns = f"user_{user.get('user_id')}_{collection}"
    rag = RagService()

    def generate():
        # store user message in session if present
        sess_id = data.get('session_id')
        if sess_id:
            try:
                session_model.add_message(sess_id, 'user', q)
            except Exception:
                pass

        # Try to load session messages to provide conversational context
        session_msgs = None
        if sess_id:
            try:
                sess = session_model.get_session(sess_id)
                session_msgs = sess.get('messages', []) if sess else None
            except Exception:
                session_msgs = None

        assistant_acc = ''
        for chunk in rag.query(q, collection=ns, top_k=3, session_messages=session_msgs):
            # If the chunk signals an error, forward it and stop
            if isinstance(chunk, str) and chunk.startswith('__ERROR__'):
                yield f'data: {chunk}\n\n'
                # persist error as assistant message
                if sess_id:
                    try:
                        session_model.add_message(sess_id, 'assistant', chunk)
                    except Exception:
                        pass
                return
            assistant_acc += chunk
            yield f'data: {chunk}\n\n'

        # when done, store assistant message in session
        if sess_id:
            try:
                session_model.add_message(sess_id, 'assistant', assistant_acc)
            except Exception:
                pass

    return Response(stream_with_context(generate()), mimetype='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@bp.route('/sessions/<session_id>/messages', methods=['GET'])
def session_messages(session_id):
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401
    sess = session_model.get_session(session_id)
    if not sess:
        return jsonify({'ok': False, 'error': 'not found'}), 404
    if str(sess.get('user_id')) != str(user.get('user_id')):
        return jsonify({'ok': False, 'error': 'forbidden'}), 403
    return jsonify({'ok': True, 'messages': sess.get('messages', [])})


@bp.route('/sessions', methods=['GET', 'POST'])
def sessions():
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401
    if request.method == 'GET':
        try:
            items = session_model.get_sessions_for_user(user.get('user_id'))
            # convert cursor results to serializable form
            def _map(s):
                return {'_id': str(s.get('_id')), 'name': s.get('name'), 'created_at': str(s.get('created_at')), 'updated_at': str(s.get('updated_at'))}
            return jsonify({'ok': True, 'sessions': [_map(s) for s in items]})
        except Exception:
            return jsonify({'ok': True, 'sessions': []})
    else:
        # create a new session for the user
        data = request.json or {}
        name = data.get('name')
        try:
            sess = session_model.create_session(user.get('user_id'), name=name)
            return jsonify({'ok': True, 'session': {'_id': str(sess.get('_id')), 'name': sess.get('name'), 'created_at': str(sess.get('created_at'))}}), 201
        except Exception:
            return jsonify({'ok': False, 'error': 'create failed'}), 500
