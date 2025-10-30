import io
from app import create_app
from app.utils.jwt_utils import create_jwt
import os


def test_upload_and_ingest(tmp_path):
    app = create_app()
    client = app.test_client()

    # Create a small temp file
    data = b"This is a test file for ingestion. Product overview sample."
    file_stream = io.BytesIO(data)
    file_stream.name = 'test_upload.txt'

    token = create_jwt({'user_id': 'testuser', 'display_id': 'testuser'})

    resp = client.post('/api/ingest/upload', data={
        'file': (file_stream, 'test_upload.txt')
    }, headers={'Authorization': f'Bearer {token}'}, content_type='multipart/form-data')

    assert resp.status_code == 200
    body = resp.get_json()
    assert body.get('ok') is True
    assert body.get('count') >= 0
