from app.security import hash_password, verify_password


def test_password_hash_can_be_verified():
    password = "TestPassword123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)


def test_wrong_password_is_rejected():
    password_hash = hash_password("TestPassword123!")

    assert not verify_password("WrongPassword123!", password_hash)