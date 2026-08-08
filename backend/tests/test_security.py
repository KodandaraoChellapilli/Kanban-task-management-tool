from backend.app.security import hash_password, verify_password


def test_hash_password_round_trips() -> None:
    stored = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", stored)


def test_hash_password_rejects_wrong_password() -> None:
    stored = hash_password("correct horse battery staple")
    assert not verify_password("wrong password", stored)


def test_hash_password_uses_a_fresh_salt_each_time() -> None:
    first = hash_password("same password")
    second = hash_password("same password")
    assert first != second
    assert verify_password("same password", first)
    assert verify_password("same password", second)


def test_verify_password_rejects_malformed_stored_hash() -> None:
    assert not verify_password("anything", "not-a-valid-hash")
