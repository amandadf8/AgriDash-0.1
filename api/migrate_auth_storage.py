import json
from pathlib import Path

from dotenv import load_dotenv

from api import auth_storage


def main():
    project_dir = Path(__file__).resolve().parent.parent
    load_dotenv(project_dir / ".env", override=False)

    if not auth_storage.configured_database_url():
        raise SystemExit("Set AGRIDASH_AUTH_DATABASE_URL before running the migration.")

    users_file = Path(__file__).resolve().parent / "auth" / "users.json"
    audit_file = Path(__file__).resolve().parent / "auth" / "audit_trail.jsonl"
    if not users_file.is_file() or not audit_file.is_file():
        raise SystemExit("Legacy auth files are missing; migration was not started.")

    accounts = json.loads(users_file.read_text(encoding="utf-8"))
    if not isinstance(accounts, list) or any(not isinstance(account, dict) for account in accounts):
        raise SystemExit("Legacy users file has an invalid format; migration was not started.")
    audit_lines = audit_file.read_text(encoding="utf-8").splitlines()

    try:
        imported_accounts, imported_audits = auth_storage.migrate_legacy_data(
            accounts, audit_lines, auth_storage.get_engine()
        )
    except auth_storage.MigrationConflictError as error:
        raise SystemExit(f"Migration stopped without overwriting existing data: {error}") from error

    print(
        "Auth migration complete: {} accounts and {} audit entries imported; "
        "identical existing rows were skipped.".format(imported_accounts, imported_audits)
    )


if __name__ == "__main__":
    main()
