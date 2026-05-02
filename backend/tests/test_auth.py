from app.auth.security import create_access_token, decode_token, hash_password, verify_password


def test_password_roundtrip() -> None:
    h = hash_password("secret123")
    assert verify_password("secret123", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip() -> None:
    t = create_access_token("a@b.com", extra={"role": "admin"})
    p = decode_token(t)
    assert p["sub"] == "a@b.com"
    assert p["role"] == "admin"
