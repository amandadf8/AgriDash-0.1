import json
import os
import threading
from hashlib import sha256

from sqlalchemy import (
    Column, Integer, MetaData, String, Table, Text, create_engine, select,
)
from sqlalchemy.exc import SQLAlchemyError


class AuthStorageError(RuntimeError):
    pass


class AuthAccountNotFoundError(RuntimeError):
    pass


_metadata = MetaData()
_users = Table(
    "agridash_auth_users",
    _metadata,
    Column("username", String(255), primary_key=True),
    Column("account_id", Integer, nullable=True),
    Column("account_json", Text, nullable=False),
)
_audit = Table(
    "agridash_auth_audit",
    _metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source_key", String(128), unique=True, nullable=True),
    Column("entry_json", Text, nullable=False),
)

_engine_lock = threading.Lock()
_engines = {}
_initialized_engines = set()


class MigrationConflictError(RuntimeError):
    pass


def configured_database_url():
    return os.getenv("AGRIDASH_AUTH_DATABASE_URL")


def get_engine(database_url=None):
    url = database_url or configured_database_url()
    if not url:
        raise RuntimeError("Set AGRIDASH_AUTH_DATABASE_URL to use persistent auth storage.")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    with _engine_lock:
        engine = _engines.get(url)
        if engine is None:
            try:
                engine = create_engine(url, pool_pre_ping=True, pool_size=1, max_overflow=0)
            except SQLAlchemyError:
                raise AuthStorageError("Persistent auth database configuration is invalid.") from None
            _engines[url] = engine
    _ensure_schema(engine)
    return engine


def _ensure_schema(engine):
    with _engine_lock:
        if engine not in _initialized_engines:
            try:
                _metadata.create_all(engine)
            except SQLAlchemyError:
                raise AuthStorageError("Persistent auth database is unavailable.") from None
            _initialized_engines.add(engine)


def serialize_account(account):
    return json.dumps(account, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def read_users(engine=None):
    db = engine or get_engine()
    _ensure_schema(db)
    try:
        with db.connect() as connection:
            rows = connection.execute(
                select(_users.c.account_json).order_by(_users.c.account_id, _users.c.username)
            ).scalars()
            return [json.loads(row) for row in rows]
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None


def save_users(accounts, engine=None):
    db = engine or get_engine()
    _ensure_schema(db)
    try:
        with db.begin() as connection:
            for account in accounts:
                username = account["username"]
                account_id = account.get("id")
                if not isinstance(account_id, int):
                    account_id = None
                values = {
                    "username": username,
                    "account_id": account_id,
                    "account_json": serialize_account(account),
                }
                exists = connection.execute(
                    select(_users.c.username).where(_users.c.username == username)
                ).first()
                if exists:
                    connection.execute(
                        _users.update().where(_users.c.username == username).values(**values)
                    )
                else:
                    connection.execute(_users.insert().values(**values))
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None


def update_existing_password_hashes(password_hashes, engine=None):
    if not password_hashes:
        raise ValueError("At least one account password hash is required.")
    if any(not username or not password_hash for username, password_hash in password_hashes.items()):
        raise ValueError("Account usernames and password hashes must not be empty.")

    db = engine or get_engine()
    _ensure_schema(db)
    try:
        with db.begin() as connection:
            rows = connection.execute(
                select(_users.c.username, _users.c.account_json)
                .where(_users.c.username.in_(password_hashes))
                .with_for_update()
            ).all()
            accounts = {username: json.loads(account_json) for username, account_json in rows}
            missing = set(password_hashes) - set(accounts)
            if missing:
                raise AuthAccountNotFoundError(
                    "Required existing auth account is missing: {}.".format(
                        ", ".join(sorted(missing))
                    )
                )

            for username, password_hash in password_hashes.items():
                account = accounts[username]
                if account.get("username") != username:
                    raise ValueError("Stored account identity does not match its username key.")
                account["password_hash"] = password_hash
                connection.execute(
                    _users.update()
                    .where(_users.c.username == username)
                    .values(account_json=serialize_account(account))
                )
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None


def append_audit(entry, engine=None):
    db = engine or get_engine()
    _ensure_schema(db)
    try:
        with db.begin() as connection:
            connection.execute(_audit.insert().values(entry_json=serialize_account(entry)))
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None


def read_audit(limit=50, engine=None):
    db = engine or get_engine()
    _ensure_schema(db)
    try:
        with db.connect() as connection:
            rows = connection.execute(
                select(_audit.c.entry_json).order_by(_audit.c.id.desc()).limit(limit)
            ).scalars()
            return [json.loads(row) for row in rows]
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None


def migrate_legacy_data(accounts, audit_lines, engine):
    _ensure_schema(engine)
    imported_accounts = 0
    imported_audits = 0

    try:
        with engine.begin() as connection:
            for account in accounts:
                username = account.get("username")
                if not isinstance(username, str) or not username:
                    raise ValueError("A legacy account has no valid username.")

                account_json = serialize_account(account)
                existing = connection.execute(
                    select(_users.c.account_json).where(_users.c.username == username)
                ).scalar_one_or_none()
                if existing is not None:
                    if existing != account_json:
                        raise MigrationConflictError(
                            "A username already exists in auth storage with different account data."
                        )
                    continue

                account_id = account.get("id")
                connection.execute(
                    _users.insert().values(
                        username=username,
                        account_id=account_id if isinstance(account_id, int) else None,
                        account_json=account_json,
                    )
                )
                imported_accounts += 1

            for line_number, raw_line in enumerate(audit_lines, start=1):
                if not raw_line.strip():
                    continue
                json.loads(raw_line)
                source_key = "legacy-v1:{}:{}".format(
                    line_number, sha256(raw_line.encode("utf-8")).hexdigest()
                )
                existing = connection.execute(
                    select(_audit.c.entry_json).where(_audit.c.source_key == source_key)
                ).scalar_one_or_none()
                if existing is not None:
                    if existing != raw_line:
                        raise MigrationConflictError(
                            "An audit entry already exists with different source data."
                        )
                    continue
                connection.execute(
                    _audit.insert().values(source_key=source_key, entry_json=raw_line)
                )
                imported_audits += 1
    except SQLAlchemyError:
        raise AuthStorageError("Persistent auth database operation failed.") from None

    return imported_accounts, imported_audits
