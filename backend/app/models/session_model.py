import os
from datetime import datetime, timezone

_IN_MEMORY_SESSIONS = {}


def _use_pymongo():
    try:
        from pymongo import MongoClient  # type: ignore
        return MongoClient
    except Exception:
        return None


MongoClient = _use_pymongo()

if MongoClient:
    try:
        client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017'))
        db = client.get_database()
        sessions = db['sessions']

        def create_session(user_id, name=None):
            sess = {
                'user_id': user_id,
                'name': name or 'New session',
                'created_at': datetime.now(timezone.utc),
                'updated_at': datetime.now(timezone.utc),
                'messages': []
            }
            res = sessions.insert_one(sess)
            sess['_id'] = res.inserted_id
            return sess


        def add_message(session_id, role, content):
            msg = {'role': role, 'content': content, 'ts': datetime.now(timezone.utc)}
            # attempt to coerce session_id into ObjectId when possible
            try:
                from bson.objectid import ObjectId
                sid = ObjectId(session_id) if not isinstance(session_id, ObjectId) else session_id
            except Exception:
                sid = session_id
            sessions.update_one({'_id': sid}, {'$push': {'messages': msg}, '$set': {'updated_at': datetime.now(timezone.utc)}})
            return msg


        def get_sessions_for_user(user_id):
            return list(sessions.find({'user_id': user_id}).sort('updated_at', -1))
        
        def get_session(session_id):
            try:
                from bson.objectid import ObjectId
                sid = ObjectId(session_id)
            except Exception:
                sid = session_id
            return sessions.find_one({'_id': sid})
    except Exception:
        MongoClient = None

if not MongoClient:
    def create_session(user_id, name=None):
        sid = f"{user_id}:{len(_IN_MEMORY_SESSIONS)+1}"
        sess = {
            '_id': sid,
            'user_id': user_id,
            'name': name or 'New session',
            'created_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc),
            'messages': []
        }
        _IN_MEMORY_SESSIONS[sid] = sess
        return sess


    def add_message(session_id, role, content):
        msg = {'role': role, 'content': content, 'ts': datetime.now(timezone.utc)}
        sess = _IN_MEMORY_SESSIONS.get(session_id)
        if not sess:
            return None
        sess['messages'].append(msg)
        sess['updated_at'] = datetime.now(timezone.utc)
        return msg


    def get_sessions_for_user(user_id):
        items = [s for s in _IN_MEMORY_SESSIONS.values() if s['user_id'] == user_id]
        return sorted(items, key=lambda s: s['updated_at'], reverse=True)


    def get_session(session_id):
        if MongoClient:
            return sessions.find_one({'_id': session_id})
        return _IN_MEMORY_SESSIONS.get(session_id)
