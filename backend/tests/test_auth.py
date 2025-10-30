import pytest
from app import create_app
from app.models.user_model import _IN_MEMORY_USERS


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_signup_missing_fields(client):
    res = client.post('/api/auth/signup', json={'display_id': 'a'})
    assert res.status_code == 400


def test_signup_password_too_short(client):
    payload = {'display_id': 'tester1', 'first_name': 'T', 'last_name': 'User', 'password': '123'}
    res = client.post('/api/auth/signup', json=payload)
    assert res.status_code == 400
    assert b'password' in res.data.lower()


def test_signup_and_signin_flow(client):
    # choose a unique display id
    payload = {'display_id': 'e2e_test_user', 'first_name': 'E2E', 'last_name': 'Test', 'password': 's3cretp@ss'}
    res = client.post('/api/auth/signup', json=payload)
    assert res.status_code in (200, 201)
    j = res.get_json()
    assert j.get('ok') is True

    # signin with credentials
    res2 = client.post('/api/auth/signin', json={'display_id': payload['display_id'], 'password': payload['password']})
    assert res2.status_code == 200
    j2 = res2.get_json()
    assert j2.get('ok') is True
