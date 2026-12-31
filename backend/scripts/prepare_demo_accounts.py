from getpass import getpass

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.auth import User, Role
from app.models.academic import Student, Faculty
from app.security.password import hash_password


def prepare_demo_accounts():

    db = SessionLocal()

    try:

        faculty_user = db.scalar(
            select(User)
            .join(Faculty, Faculty.user_id == User.id)
            .join(Role, Role.id == User.role_id)
            .where(
                Role.code == "FACULTY",
                User.is_active.is_(True),
                Faculty.is_active.is_(True),
            )
            .order_by(Faculty.id)
            .limit(1)
        )

        student_user = db.scalar(
            select(User)
            .join(Student, Student.user_id == User.id)
            .join(Role, Role.id == User.role_id)
            .where(
                Role.code == "STUDENT",
                User.is_active.is_(True),
                Student.is_active.is_(True),
            )
            .order_by(Student.id)
            .limit(1)
        )

        exam_cell_user = db.scalar(
            select(User)
            .join(Role, Role.id == User.role_id)
            .where(
                Role.code == "EXAM_CELL",
                User.is_active.is_(True),
            )
            .order_by(User.id)
            .limit(1)
        )

        accounts = {
            "FACULTY": faculty_user,
            "STUDENT": student_user,
            "EXAM_CELL": exam_cell_user,
        }

        if any(user is None for user in accounts.values()):
            raise RuntimeError(
                "One or more demonstration accounts are missing."
            )

        print("\nDEMONSTRATION ACCOUNTS")
        print("-" * 55)

        for role, user in accounts.items():
            print(f"{role}: {user.email}")

        print(
            "\nThis script resets passwords for the "
            "three accounts listed above."
        )

        confirmation = input(
            "Confirm these are local demo accounts (yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("No changes made.")
            return

        password = getpass(
            "Enter a new local demonstration password: "
        )

        confirm_password = getpass(
            "Confirm password: "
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

        for user in accounts.values():
            user.password_hash = hash_password(password)

        db.commit()

        print("\nDemonstration accounts prepared successfully.")
        print("Administrator account remains unchanged.")
        print("No passwords have been printed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    prepare_demo_accounts()