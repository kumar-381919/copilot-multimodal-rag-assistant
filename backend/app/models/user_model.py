import os
from datetime import datetime, timezone


_IN_MEMORY_USERS = {}


def _use_pymongo():
    try:
        from pymongo import MongoClient, ASCENDING  # type: ignore
        return MongoClient, ASCENDING
    except Exception:
        return None, None


MongoClient, ASCENDING = _use_pymongo()

if MongoClient:
    try:
        client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017'))
        db = client.get_database()
        users = db['users']
        try:
            users.create_index([('display_id', ASCENDING)], unique=True)
        except Exception:
            pass

        def create_user(display_id, first_name, last_name, password_hash):
            # normalize display_id for consistent lookups (lowercase, trimmed)
            display_id_norm = display_id.strip().lower()
            user = {
                'display_id': display_id_norm,
                'first_name': first_name,
                'last_name': last_name,
                'password_hash': password_hash,
                'created_at': datetime.now(timezone.utc),
            }
            try:
                res = users.insert_one(user)
                user['_id'] = res.inserted_id
                return user
            except Exception as e:
                # If duplicate key or other write error happened, try to return existing user
                try:
                    existing = users.find_one({'display_id': display_id_norm})
                    if existing:
                        return existing
                except Exception:
                    pass
                # re-raise original if we couldn't recover
                raise


        def find_by_display_id(display_id):
            if not display_id:
                return None
            return users.find_one({'display_id': display_id.strip().lower()})
        
        def update_user_by_id(user_id, updates: dict):
            try:
                users.update_one({'_id': user_id}, {'$set': updates})
                return True
            except Exception:
                return False
        
        def update_user_by_display_id(display_id, updates: dict):
            try:
                users.update_one({'display_id': display_id.strip().lower()}, {'$set': updates})
                return True
            except Exception:
                return False
    except Exception:
        # fallback to in-memory if connection fails
        MongoClient = None

if not MongoClient:
    def create_user(display_id, first_name, last_name, password_hash):
        # normalize display_id for consistent lookups in-memory
        display_id_norm = display_id.strip().lower()
        user = {
            '_id': display_id_norm,
            'display_id': display_id_norm,
            'first_name': first_name,
            'last_name': last_name,
            'password_hash': password_hash,
            'created_at': datetime.now(timezone.utc),
        }
        _IN_MEMORY_USERS[display_id_norm] = user
        return user


    def find_by_display_id(display_id):
        if not display_id:
            return None
        return _IN_MEMORY_USERS.get(display_id.strip().lower())
    
    def update_user_by_id(user_id, updates: dict):
        # user_id is stored as display_id in in-memory mode (normalized)
        u = _IN_MEMORY_USERS.get(user_id if not isinstance(user_id, str) else user_id.strip().lower())
        if not u:
            return False
        u.update(updates)
        return True

    def update_user_by_display_id(display_id, updates: dict):
        u = _IN_MEMORY_USERS.get(display_id.strip().lower())
        if not u:
            return False
        u.update(updates)
        return True
