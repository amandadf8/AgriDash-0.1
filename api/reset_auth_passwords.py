import getpass
import sys

from api import auth_storage
from api.auth_passwords import pwd_context


TARGET_USERNAMES = ("superadmin", "user")
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_BYTES = 72


def _validate_accounts(accounts, source):
    matches = {
        username: [account for account in accounts if account.get("username") == username]
        for username in TARGET_USERNAMES
    }
    missing = [username for username, found in matches.items() if not found]
    duplicates = [username for username, found in matches.items() if len(found) > 1]
    if missing:
        raise auth_storage.AuthAccountNotFoundError(
            "{} is missing required account(s): {}.".format(source, ", ".join(missing))
        )
    if duplicates:
        raise ValueError(
            "{} has duplicate target account(s): {}.".format(source, ", ".join(duplicates))
        )
    return {username: found[0] for username, found in matches.items()}


def _validate_passwords(passwords):
    if set(passwords) != set(TARGET_USERNAMES):
        raise ValueError("A new password must be provided for each target account.")
    for password in passwords.values():
        password_bytes = password.encode("utf-8")
        if len(password) < MIN_PASSWORD_LENGTH or len(password_bytes) > MAX_PASSWORD_BYTES:
            raise ValueError("Each password must be at least 12 characters and at most 72 UTF-8 bytes.")


def reset_passwords(passwords, engine):
    _validate_passwords(passwords)
    database_accounts = auth_storage.read_users(engine)
    _validate_accounts(database_accounts, "Database")

    password_hashes = {
        username: pwd_context.hash(password)
        for username, password in passwords.items()
    }
    if not all(
        pwd_context.verify(passwords[username], password_hashes[username])
        for username in TARGET_USERNAMES
    ):
        raise RuntimeError("Password hash verification failed before update.")

    auth_storage.update_existing_password_hashes(password_hashes, engine)
    updated_accounts = auth_storage.read_users(engine)
    updated_by_username = _validate_accounts(updated_accounts, "Database after reset")
    results = {}
    for username in TARGET_USERNAMES:
        try:
            results[username] = pwd_context.verify(
                passwords[username], updated_by_username[username]["password_hash"]
            )
        except (TypeError, ValueError):
            results[username] = False
    return results


def _prompt_for_password(username):
    password = getpass.getpass("Password baru untuk {}: ".format(username))
    confirmation = getpass.getpass("Ulangi password baru untuk {}: ".format(username))
    if password != confirmation:
        raise ValueError("Konfirmasi password tidak cocok.")
    return password


def main():
    if not auth_storage.configured_database_url():
        raise SystemExit("Set AGRIDASH_AUTH_DATABASE_URL in the terminal environment.")

    try:
        engine = auth_storage.get_engine()
        _validate_accounts(auth_storage.read_users(engine), "Database")
        passwords = {
            username: _prompt_for_password(username)
            for username in TARGET_USERNAMES
        }
        results = reset_passwords(passwords, engine)
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(str(error)) from None

    for username in TARGET_USERNAMES:
        print("{}: {}".format(username, results[username]))
    if not all(results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
