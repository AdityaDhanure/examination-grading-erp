from sqlalchemy import select, func
from sqlalchemy.orm import joinedload

from app.database.session import SessionLocal
from app.models.auth import Role, User
from app.security.roles import DEFAULT_ROLES, RoleCode


def main():

    print("=" * 65)
    print("AUTHENTICATION DATABASE VERIFICATION")
    print("=" * 65)

    with SessionLocal() as db:

        roles = db.scalars(
            select(Role).order_by(Role.id)
        ).all()

        users = db.scalars(
            select(User)
            .options(joinedload(User.role))
            .order_by(User.id)
        ).all()

        print(f"Total roles: {len(roles)}")
        print(f"Total users: {len(users)}")

        print("\nSYSTEM ROLES")

        for role in roles:
            print(
                f"ID: {role.id} | "
                f"Code: {role.code} | "
                f"Name: {role.name}"
            )

        print("\nSYSTEM USERS")

        for user in users:
            print(
                f"ID: {user.id} | "
                f"Name: {user.full_name} | "
                f"Email: {user.email} | "
                f"Role: {user.role.code} | "
                f"Active: {user.is_active}"
            )

        expected_roles = {
            role["code"]
            for role in DEFAULT_ROLES
        }

        actual_roles = {
            role.code
            for role in roles
        }

        admin_count = db.scalar(
            select(func.count(User.id))
            .join(Role)
            .where(
                Role.code == RoleCode.ADMIN.value,
                User.is_active.is_(True),
            )
        )

        valid_hashes = all(
            user.password_hash.startswith("$argon2id$")
            and len(user.password_hash) <= 255
            for user in users
        )

        checks = {
            "Required roles available":
                expected_roles.issubset(actual_roles),

            "Unique role codes":
                len(actual_roles) == len(roles),

            "Active administrator available":
                admin_count >= 1,

            "Argon2id hash format":
                bool(users) and valid_hashes,

            "Unique user emails":
                len({user.email for user in users})
                == len(users),
        }

        print("\nVERIFICATION CHECKS")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"[{status}] {name}")

        print("-" * 65)

        if all(checks.values()):

            print(
                "FINAL RESULT: "
                "AUTHENTICATION DATABASE VERIFICATION PASSED"
            )

        else:

            print(
                "FINAL RESULT: "
                "AUTHENTICATION DATABASE VERIFICATION FAILED"
            )

            raise SystemExit(1)

        print("=" * 65)


if __name__ == "__main__":
    main()