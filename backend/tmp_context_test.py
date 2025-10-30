from app import create_app
from app.models import user_model, session_model
from app.utils.jwt_utils import create_jwt

app = create_app()
client = app.test_client()
# create test user
u = user_model.create_user('tester','Test','User','pw')
print('created user', u)

token = create_jwt({'user_id': str(u.get('_id') or u.get('display_id')), 'display_id': u.get('display_id')})
print('token', token)
# create session via API
r = client.post('/api/auth/sessions', headers={'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}, json={'name':'conv1'})
print('create session', r.status_code, r.get_data(as_text=True))
js = r.get_json()
sid = js.get('session',{}).get('_id')
print('session id', sid)
# send first message
r1 = client.post('/api/chat/rag/query', headers={'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}, json={'query':'My name is Alice','session_id': sid})
print('first post', r1.status_code)
print(r1.get_data(as_text=True))
# check stored messages
r2 = client.get(f'/api/auth/sessions/{sid}/messages', headers={'Authorization': f'Bearer {token}'})
print('messages after first', r2.status_code, r2.get_data(as_text=True))
# send followup
r3 = client.post('/api/chat/rag/query', headers={'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}, json={'query':'What is my name?','session_id': sid})
print('second post', r3.status_code)
print(r3.get_data(as_text=True))
