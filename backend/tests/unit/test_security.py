from app.core.security import hash_password, verify_password, create_access_token, decode_access_token


def test_password_hash_and_verify():
    plain = "mysecretpassword123"
    hashed = hash_password(plain)

    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_jwt_create_and_decode():
    token = create_access_token(data={"user_id": 1, "email": "test@example.com"})
    payload = decode_access_token(token)

    assert payload is not None
    assert payload["user_id"] == 1
    assert payload["email"] == "test@example.com"


def test_invalid_token_returns_none():
    assert decode_access_token("not.a.valid.token") is None