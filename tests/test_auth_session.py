import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from api import main as api_main
from api import auth_storage
from api import reset_auth_passwords
from api.main import app, get_current_user


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_auth_storage_from_external_environment(monkeypatch):
    monkeypatch.delenv("AGRIDASH_AUTH_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)


def test_current_user_requires_token():
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_vercel_routes_reach_fastapi_and_frontend_assets():
    health = client.get("/health")
    docs = client.get("/docs")
    schema = client.get("/openapi.json")
    login_page = client.get("/")
    login_script = client.get("/login.js")
    login_style = client.get("/login.css")
    login_image = client.get("/aset/loginKiri.jpg")
    app_mount_page = client.get("/app/login.html")

    assert health.status_code == 200
    assert docs.status_code == 200
    assert schema.status_code == 200
    assert "/api/v1/auth/login" in schema.json()["paths"]
    assert login_page.status_code == 200
    assert "text/html" in login_page.headers["content-type"]
    assert login_script.status_code == 200
    assert login_style.status_code == 200
    assert login_image.status_code == 200
    assert app_mount_page.status_code == 200


def test_login_path_reaches_fastapi_auth_route(monkeypatch):
    monkeypatch.setattr(api_main, "read_users", lambda: [])

    response = client.post(
        "/api/v1/auth/login",
        data={"username": "not-found", "password": "not-a-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Username atau password salah."


@pytest.mark.parametrize("role", ["super_admin", "admin", "user"])
def test_current_user_returns_backend_identity_and_role(role):
    previous_override = app.dependency_overrides.get(get_current_user)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "pengguna",
        "role": role,
        "must_change_password": False,
    }
    try:
        response = client.get("/api/v1/auth/me")
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_override

    assert response.status_code == 200
    assert response.json() == {
        "username": "pengguna",
        "role": role,
        "must_change_password": False,
    }


def test_login_form_issues_token_and_rejects_wrong_password(monkeypatch):
    password_hash = api_main.pwd_context.hash("test-password-123")
    users = [{
        "id": 1,
        "username": "pengguna",
        "password_hash": password_hash,
        "role": "admin",
        "must_change_password": False,
    }]
    monkeypatch.setattr(api_main, "read_users", lambda: users.copy())
    monkeypatch.setattr(api_main, "write_audit", lambda *args, **kwargs: None)

    success = client.post(
        "/api/v1/auth/login",
        data={"username": "pengguna", "password": "test-password-123"},
    )
    assert success.status_code == 200
    assert success.json()["token_type"] == "bearer"

    identity = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {success.json()['access_token']}"},
    )
    assert identity.status_code == 200
    assert identity.json() == {
        "username": "pengguna",
        "role": "admin",
        "must_change_password": False,
    }

    failure = client.post(
        "/api/v1/auth/login",
        data={"username": "pengguna", "password": "incorrect-password"},
    )
    assert failure.status_code == 401


def test_admin_cannot_register_users(monkeypatch):
    users = [{
        "id": 1,
        "username": "admin_demo",
        "role": "admin",
        "password_hash": "",
        "must_change_password": False,
    }]
    monkeypatch.setattr(api_main, "read_users", lambda: users.copy())
    monkeypatch.setattr(api_main, "save_users", lambda _: pytest.fail("Users must not be changed."))
    token = api_main.create_access_token({"sub": "admin_demo", "role": "admin"})

    response = client.post(
        "/api/v1/auth/register",
        json={"username": "new_user", "password": "rahasia123", "role": "user"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_user_cannot_access_upload_or_audit(monkeypatch):
    user = {
        "id": 1,
        "username": "viewer",
        "role": "user",
        "password_hash": "",
        "must_change_password": False,
    }
    monkeypatch.setattr(api_main, "read_users", lambda: [user])
    token = api_main.create_access_token({"sub": "viewer", "role": "user"})
    headers = {"Authorization": f"Bearer {token}"}

    upload = client.post(
        "/api/v1/tanaman-pangan/upload",
        files={"file": ("dataset.csv", "content", "text/csv")},
        headers=headers,
    )
    audit = client.get("/api/v1/audit-trail", headers=headers)

    assert upload.status_code == 403
    assert audit.status_code == 403


def test_admin_endpoints_require_a_token():
    upload = client.post(
        "/api/v1/tanaman-pangan/upload",
        files={"file": ("dataset.csv", "content", "text/csv")},
    )
    audit = client.get("/api/v1/audit-trail")

    assert upload.status_code == 401
    assert audit.status_code == 401


def test_demo_accounts_are_seeded_hashed_and_preserve_existing_users(monkeypatch, tmp_path):
    users_file = tmp_path / "users.json"
    monkeypatch.setattr(api_main, "AUTH_DIR", tmp_path)
    monkeypatch.setattr(api_main, "USERS_FILE", users_file)
    monkeypatch.setattr(api_main, "write_audit", lambda *args, **kwargs: None)
    users_file.write_text(json.dumps([{
        "id": 7,
        "username": "existing",
        "role": "admin",
        "password_hash": "preserve",
    }]), encoding="utf-8")

    users = api_main.read_users()
    accounts = {user["username"]: user for user in users}

    assert accounts["existing"]["password_hash"] == "preserve"
    assert accounts["superadmin"]["role"] == "super_admin"
    assert accounts["user"]["role"] == "user"
    assert accounts["superadmin"]["must_change_password"] is True
    assert accounts["user"]["must_change_password"] is True
    for account in api_main.BOOTSTRAP_ACCOUNTS:
        stored = accounts[account["username"]]
        assert stored["password_hash"] != account["password"]
        assert api_main.pwd_context.verify(account["password"], stored["password_hash"])
        login = client.post(
            "/api/v1/auth/login",
            data={"username": account["username"], "password": account["password"]},
        )
        assert login.status_code == 200
        assert login.json()["role"] == account["role"]
        assert login.json()["must_change_password"] is True

    superadmin = accounts["superadmin"]
    superadmin["password_hash"] = api_main.pwd_context.hash("Replacement-Password-123!")
    superadmin["must_change_password"] = False
    api_main.save_users(users)

    updated = api_main.read_users()
    assert sum(user["username"] == "superadmin" for user in updated) == 1
    assert any(user["username"] == "existing" for user in updated)
    seeded_superadmin = next(user for user in updated if user["username"] == "superadmin")
    assert seeded_superadmin["must_change_password"] is False
    assert api_main.pwd_context.verify("Replacement-Password-123!", seeded_superadmin["password_hash"])


def test_existing_bootstrap_accounts_keep_hash_role_and_flags(monkeypatch, tmp_path):
    accounts = [
        {
            "id": 4,
            "username": "superadmin",
            "password_hash": api_main.pwd_context.hash("existing-password"),
            "role": "admin",
            "must_change_password": False,
            "bootstrap_version": 0,
            "custom_status": "preserve",
        },
        {
            "id": 5,
            "username": "user",
            "password_hash": api_main.pwd_context.hash("another-existing-password"),
            "role": "user",
            "must_change_password": False,
            "bootstrap_version": 1,
        },
    ]
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(accounts), encoding="utf-8")
    monkeypatch.setattr(api_main, "AUTH_DIR", tmp_path)
    monkeypatch.setattr(api_main, "USERS_FILE", users_file)
    monkeypatch.setattr(
        api_main,
        "BOOTSTRAP_ACCOUNTS",
        (
            {"username": "superadmin", "role": "super_admin", "password": "unrelated-initial"},
            {"username": "user", "role": "user", "password": "unrelated-initial"},
        ),
    )
    monkeypatch.delenv("AGRIDASH_AUTH_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)

    loaded = api_main.read_users()

    assert loaded == accounts
    assert api_main.pwd_context.verify("existing-password", loaded[0]["password_hash"])
    assert api_main.pwd_context.verify("another-existing-password", loaded[1]["password_hash"])
    assert json.loads(users_file.read_text(encoding="utf-8")) == accounts


def test_auth_migration_preserves_existing_hashes_and_is_idempotent(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    password_hash = api_main.pwd_context.hash("legacy-password")
    accounts = [{
        "id": 9,
        "username": "legacy",
        "password_hash": password_hash,
        "role": "admin",
        "must_change_password": False,
    }]
    audit_lines = ['{"username":"legacy","aktivitas":"Login","details":"Login berhasil","waktu":"01-01-2024 10:00:00"}']

    assert auth_storage.migrate_legacy_data(accounts, audit_lines, engine) == (1, 1)
    assert auth_storage.migrate_legacy_data(accounts, audit_lines, engine) == (0, 0)
    migrated = auth_storage.read_users(engine)

    assert migrated == accounts
    assert migrated[0]["password_hash"] == password_hash
    assert api_main.pwd_context.verify("legacy-password", migrated[0]["password_hash"])
    assert auth_storage.read_audit(engine=engine) == [json.loads(audit_lines[0])]

    monkeypatch.setattr(api_main, "read_users", lambda: migrated)
    monkeypatch.setattr(api_main, "write_audit", lambda *args, **kwargs: None)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "legacy", "password": "legacy-password"},
    )
    assert response.status_code == 200


def test_auth_migration_does_not_overwrite_conflicting_accounts():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    existing = {
        "id": 1,
        "username": "existing",
        "password_hash": api_main.pwd_context.hash("preserved-password"),
        "role": "user",
        "must_change_password": False,
    }
    auth_storage.save_users([existing], engine)
    conflicting = dict(existing, role="admin")

    with pytest.raises(auth_storage.MigrationConflictError):
        auth_storage.migrate_legacy_data([conflicting], [], engine)

    assert auth_storage.read_users(engine) == [existing]


def test_controlled_password_reset_updates_database_hashes_and_reports_verification(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    accounts = [
        {
            "id": 3,
            "username": "superadmin",
            "password_hash": api_main.pwd_context.hash("old-superadmin-password"),
            "role": "super_admin",
            "must_change_password": False,
            "bootstrap_version": 1,
        },
        {
            "id": 8,
            "username": "user",
            "password_hash": api_main.pwd_context.hash("old-user-password"),
            "role": "user",
            "must_change_password": False,
            "bootstrap_version": 1,
        },
        {
            "id": 11,
            "username": "other",
            "password_hash": api_main.pwd_context.hash("unchanged-password"),
            "role": "admin",
            "must_change_password": False,
        },
    ]
    auth_storage.save_users(accounts, engine)
    audit_entry = {
        "username": "superadmin",
        "aktivitas": "existing audit event",
        "details": "preserve",
        "waktu": "01-01-2024 10:00:00",
    }
    auth_storage.append_audit(audit_entry, engine)

    new_passwords = {
        "superadmin": "New-Superadmin-Password-123!",
        "user": "New-User-Password-456!",
    }
    results = reset_auth_passwords.reset_passwords(new_passwords, engine)

    database_account_list = auth_storage.read_users(engine)
    database_accounts = {account["username"]: account for account in database_account_list}
    original_by_username = {account["username"]: account for account in accounts}
    assert results == {"superadmin": True, "user": True}
    for username, password in new_passwords.items():
        assert api_main.pwd_context.verify(
            password, database_accounts[username]["password_hash"]
        )
        for key in original_by_username[username]:
            if key != "password_hash":
                assert database_accounts[username][key] == original_by_username[username][key]

    assert database_accounts["other"] == accounts[2]
    assert auth_storage.read_audit(engine=engine) == [audit_entry]

    monkeypatch.setattr(api_main, "read_users", lambda: database_account_list)
    monkeypatch.setattr(api_main, "write_audit", lambda *args, **kwargs: None)
    for username, password in new_passwords.items():
        login = client.post(
            "/api/v1/auth/login",
            data={"username": username, "password": password},
        )
        assert login.status_code == 200
    assert auth_storage.read_audit(engine=engine) == [audit_entry]


def test_controlled_password_reset_is_atomic_when_a_target_account_is_missing():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    existing = {
        "id": 1,
        "username": "superadmin",
        "password_hash": api_main.pwd_context.hash("preserved-password"),
        "role": "super_admin",
        "must_change_password": False,
    }
    auth_storage.save_users([existing], engine)

    with pytest.raises(auth_storage.AuthAccountNotFoundError):
        reset_auth_passwords.reset_passwords(
            {
                "superadmin": "New-Superadmin-Password-123!",
                "user": "New-User-Password-456!",
            },
            engine,
        )

    assert auth_storage.read_users(engine) == [existing]


def test_reset_script_prints_only_per_account_verification_results(monkeypatch, capsys):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    auth_storage.save_users([
        {
            "id": 3,
            "username": "superadmin",
            "password_hash": api_main.pwd_context.hash("old-superadmin-password"),
            "role": "super_admin",
        },
        {
            "id": 8,
            "username": "user",
            "password_hash": api_main.pwd_context.hash("old-user-password"),
            "role": "user",
        },
    ], engine)
    entered_passwords = iter([
        "New-Superadmin-Password-123!",
        "New-Superadmin-Password-123!",
        "New-User-Password-456!",
        "New-User-Password-456!",
    ])
    monkeypatch.setattr(auth_storage, "configured_database_url", lambda: "configured")
    monkeypatch.setattr(auth_storage, "get_engine", lambda: engine)
    monkeypatch.setattr(
        reset_auth_passwords.getpass,
        "getpass",
        lambda _prompt: next(entered_passwords),
    )

    reset_auth_passwords.main()

    output = capsys.readouterr().out
    assert output.splitlines() == ["superadmin: True", "user: True"]
    assert all(password not in output for password in [
        "New-Superadmin-Password-123!",
        "New-User-Password-456!",
    ])


def test_vercel_requires_persistent_auth_database(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")

    with pytest.raises(RuntimeError, match="Persistent auth storage is required on Vercel"):
        api_main.read_users()


def test_auth_storage_errors_do_not_expose_database_url():
    database_password = "must-not-appear-in-errors"

    with pytest.raises(auth_storage.AuthStorageError) as error:
        auth_storage.get_engine(
            "unsupported://user:{}@database.invalid/auth".format(database_password)
        )

    assert database_password not in str(error.value)


def test_bootstrap_user_must_change_password_before_super_admin_actions(monkeypatch):
    password_hash = api_main.pwd_context.hash("super123")
    superadmin = {
        "id": 1,
        "username": "superadmin",
        "role": "super_admin",
        "password_hash": password_hash,
        "must_change_password": True,
    }
    monkeypatch.setattr(api_main, "read_users", lambda: [superadmin])
    token = api_main.create_access_token({"sub": "superadmin", "role": "super_admin"})

    response = client.get("/api/v1/audit-trail", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403
    assert "Ganti password" in response.json()["detail"]


def test_change_password_clears_forced_change_flag(monkeypatch):
    user = {
        "id": 1,
        "username": "viewer",
        "role": "user",
        "password_hash": api_main.pwd_context.hash("user123"),
        "must_change_password": True,
    }
    users = [user]
    monkeypatch.setattr(api_main, "read_users", lambda: users)
    monkeypatch.setattr(api_main, "save_users", lambda _: None)
    monkeypatch.setattr(api_main, "write_audit", lambda *args, **kwargs: None)
    token = api_main.create_access_token({"sub": "viewer", "role": "user"})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "user123",
            "new_password": "New-Strong-Password-123!",
        },
        headers=headers,
    )
    identity = client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    assert identity.status_code == 200
    assert identity.json()["must_change_password"] is False
    assert api_main.pwd_context.verify("New-Strong-Password-123!", user["password_hash"])


def test_production_startup_requires_demo_password_changes(monkeypatch):
    user = {"username": "user", "must_change_password": True}
    monkeypatch.setattr(api_main, "APP_ENVIRONMENT", "production")
    monkeypatch.setattr(api_main, "read_users", lambda: [user])

    with pytest.raises(RuntimeError, match="initial demo passwords"):
        with TestClient(app):
            pass
