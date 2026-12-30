from getpass import getpass

from email_validator import (
    EmailNotValidError,
    validate_email,
)
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.auth import Role, User
from app.security.password import hash_password
from app.security.roles import DEFAULT_ROLES, RoleCode


def seed_roles(db):
    """Insert missing system roles."""

    created_count = 0

    for role_data in DEFAULT_ROLES:

        existing_role = db.scalar(
            select(Role).where(
                Role.code == role_data["code"]
            )
        )

        if existing_role:
            print(
                f"[EXISTS] Role: {existing_role.code}"
            )
            continue

        role = Role(**role_data)

        db.add(role)

        created_count += 1

        print(f"[CREATED] Role: {role.code}")

    db.flush()

    return created_count


def seed_admin(db):
    """Create the initial administrator account."""

    admin_role = db.scalar(
        select(Role).where(
            Role.code == RoleCode.ADMIN.value
        )
    )

    if admin_role is None:
        raise RuntimeError(
            "Administrator role is not available."
        )

    existing_admin = db.scalar(
        select(User).where(
            User.role_id == admin_role.id
        )
    )

    if existing_admin:

        print("[EXISTS] Administrator account")
        print(f"Email: {existing_admin.email}")
        print(f"Active: {existing_admin.is_active}")

        return False

    print("\nCreate initial administrator account")

    full_name = input(
        "Administrator full name: "
    ).strip()

    if not full_name or len(full_name) > 150:
        raise ValueError(
            "Full name must contain 1 to 150 characters."
        )

    raw_email = input(
        "Administrator email: "
    ).strip()

    try:
        email = validate_email(
            raw_email,
            check_deliverability=False,
        ).normalized.lower()

    except EmailNotValidError as exc:
        raise ValueError(
            "Invalid administrator email address."
        ) from exc

    if len(email) > 255:
        raise ValueError("Email address is too long.")

    existing_user = db.scalar(
        select(User).where(
            User.email == email
        )
    )

    if existing_user:
        raise ValueError(
            "An account with this email already exists."
        )

    password = getpass(
        "Administrator password: "
    )

    confirm_password = getpass(
        "Confirm administrator password: "
    )

    if password != confirm_password:
        raise ValueError("Passwords do not match.")

    if not 12 <= len(password) <= 128:
        raise ValueError(
            "Password must contain 12 to 128 characters."
        )

    if not password.strip():
        raise ValueError(
            "Password cannot contain only whitespace."
        )

    admin = User(
        role_id=admin_role.id,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        is_active=True,
    )

    db.add(admin)
    db.flush()

    print("\n[CREATED] Administrator account")
    print(f"User ID: {admin.id}")
    print(f"Email: {admin.email}")
    print(f"Role: {admin_role.code}")

    return True


def main():

    print("=" * 65)
    print("EXAMINATIONS AND GRADING ERP")
    print("AUTHENTICATION DATABASE INITIALIZATION")
    print("=" * 65)

    with SessionLocal() as db:

        try:

            roles_created = seed_roles(db)

            admin_created = seed_admin(db)

            db.commit()

            print("-" * 65)
            print(f"New roles created: {roles_created}")
            print(
                f"Administrator created: {admin_created}"
            )
            print(
                "FINAL RESULT: AUTHENTICATION SEEDING PASSED"
            )
            print("=" * 65)

        except Exception as exc:

            db.rollback()

            print(
                f"Seeding failed: {type(exc).__name__}"
            )

            if isinstance(exc, ValueError):
                print(str(exc))

            print("Database changes rolled back.")

            raise SystemExit(1) from None


if __name__ == "__main__":
    main()