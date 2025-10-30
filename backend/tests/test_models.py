from app.models.user_model import create_user, find_by_display_id


def test_user_model_create_find():
    # This is a light smoke test; requires local Mongo or mocking in real tests
    dummy = create_user('testuser', 'Test', 'User', b'hash')
    found = find_by_display_id('testuser')
    assert found is not None
