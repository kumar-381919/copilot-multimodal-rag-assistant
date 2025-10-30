import json
from app import create_app
app = create_app()
client = app.test_client()
resp = client.post('/api/chat/query', json={'messages':[{'role':'user','content':'Hello'}]})
print('status', resp.status_code)
print('data:')
print(resp.get_data(as_text=True))
