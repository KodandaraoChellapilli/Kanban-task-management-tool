from fastapi.testclient import TestClient

from backend.app import main, session

from .conftest import login, register


def test_login_rejects_invalid_credentials(client: TestClient) -> None:
    response = login(client, "user", "wrong")
    assert response.status_code == 401


def test_login_rejects_unknown_username(client: TestClient) -> None:
    response = login(client, "nobody", "password")
    assert response.status_code == 401


def test_login_accepts_seeded_credentials_and_sets_cookie(client: TestClient) -> None:
    response = login(client)
    assert response.status_code == 200
    assert session.SESSION_COOKIE_NAME in response.cookies


def test_me_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/me")
    assert response.status_code == 401


def test_me_returns_username_when_authenticated(client: TestClient) -> None:
    login(client)
    response = client.get("/api/me")
    assert response.status_code == 200
    assert response.json() == {"authenticated": True, "username": "user"}


def test_session_cookie_is_not_a_guessable_static_value(client: TestClient) -> None:
    response = client.get("/api/me", cookies={session.SESSION_COOKIE_NAME: "user-session"})
    assert response.status_code == 401

    response = client.get("/api/me", cookies={session.SESSION_COOKIE_NAME: "anything-guessed"})
    assert response.status_code == 401


def test_logout_clears_cookie(client: TestClient) -> None:
    login(client)
    response = client.post("/api/logout")
    assert response.status_code == 200

    follow_up = client.get("/api/me")
    assert follow_up.status_code == 401


def test_register_creates_a_new_account_and_signs_in(client: TestClient) -> None:
    response = register(client, "alice", "a-strong-password")
    assert response.status_code == 200
    assert session.SESSION_COOKIE_NAME in response.cookies

    me_response = client.get("/api/me")
    assert me_response.status_code == 200
    assert me_response.json() == {"authenticated": True, "username": "alice"}


def test_register_then_login_round_trip(client: TestClient) -> None:
    register(client, "alice", "a-strong-password")
    client.post("/api/logout")

    login_response = login(client, "alice", "a-strong-password")
    assert login_response.status_code == 200

    me_response = client.get("/api/me")
    assert me_response.json()["username"] == "alice"


def test_register_rejects_duplicate_username(client: TestClient) -> None:
    register(client, "alice", "a-strong-password")
    response = register(client, "alice", "another-password")
    assert response.status_code == 409


def test_register_rejects_blank_username(client: TestClient) -> None:
    response = register(client, "   ", "a-strong-password")
    assert response.status_code == 400


def test_register_rejects_short_password(client: TestClient) -> None:
    response = register(client, "alice", "short")
    assert response.status_code == 400


def test_new_users_start_with_no_saved_password_in_responses(client: TestClient) -> None:
    response = register(client, "alice", "a-strong-password")
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_sessions_are_isolated_per_user(client: TestClient) -> None:
    # Two independent clients (distinct cookie jars) simulate two users with
    # concurrently active sessions against the same running backend.
    with TestClient(main.app) as alice_client:
        register(alice_client, "alice", "alice-password")
        register(client, "bob", "bob-password")

        assert (
            alice_client.cookies[session.SESSION_COOKIE_NAME]
            != client.cookies[session.SESSION_COOKIE_NAME]
        )

        me_as_bob = client.get("/api/me")
        assert me_as_bob.json()["username"] == "bob"

        me_as_alice = alice_client.get("/api/me")
        assert me_as_alice.json()["username"] == "alice"
