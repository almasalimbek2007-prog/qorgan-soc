import jwt
import pytest

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.schemas.user import validate_password_strength


def test_password_hash_is_argon2_and_verifies():
    h = hash_password("Str0ng!Passw0rd")
    assert h.startswith("$argon2id$")
    assert "Str0ng" not in h
    assert verify_password("Str0ng!Passw0rd", h)
    assert not verify_password("wrong", h)
    assert not verify_password("anything", None)


def test_token_roundtrip_and_tamper_detection():
    token, ttl = create_access_token("42", "analyst")
    assert ttl > 0
    payload = decode_access_token(token)
    assert payload["sub"] == "42" and payload["role"] == "analyst"
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token[:-2] + ("AA" if token[-2:] != "AA" else "BB"))


def test_token_signed_with_other_key_rejected():
    forged = jwt.encode({"sub": "1", "role": "admin", "type": "access", "iat": 0, "exp": 9999999999},
                        "attacker-key-attacker-key-attacker-key", algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(forged)


@pytest.mark.parametrize("pw", ["short1!A", "alllowercase123!", "ALLUPPERCASE123!", "NoDigitsHere!!!", "NoSpecial12345"])
def test_weak_passwords_rejected(pw):
    with pytest.raises(ValueError):
        validate_password_strength(pw)
