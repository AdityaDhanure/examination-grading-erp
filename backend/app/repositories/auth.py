from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.auth import AuditLog, Role, User


class AuthRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_user_by_email(
        self,
        email: str,
    ) -> User | None:

        statement = (
            select(User)
            .options(joinedload(User.role))
            .where(User.email == email.strip().lower())
        )

        return self.db.scalar(statement)

    def get_user_by_id(
        self,
        user_id: int,
    ) -> User | None:

        statement = (
            select(User)
            .options(joinedload(User.role))
            .where(User.id == user_id)
        )

        return self.db.scalar(statement)

    def get_role_by_code(
        self,
        role_code: str,
    ) -> Role | None:

        statement = select(Role).where(
            Role.code == role_code
        )

        return self.db.scalar(statement)

    def list_roles(self) -> list[Role]:

        statement = select(Role).order_by(Role.id)

        return list(
            self.db.scalars(statement).all()
        )

    def list_users(self) -> list[User]:

        statement = (
            select(User)
            .options(joinedload(User.role))
            .order_by(User.id)
        )

        return list(
            self.db.scalars(statement).all()
        )

    def create_user(
        self,
        full_name: str,
        email: str,
        password_hash: str,
        role: Role,
    ) -> User:

        user = User(
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            role=role,
            is_active=True,
        )

        self.db.add(user)
        self.db.flush()

        return user

    def create_audit_log(
        self,
        action: str,
        user_id: int | None = None,
        entity_type: str | None = None,
        entity_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:

        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )

        self.db.add(audit_log)
        self.db.flush()

        return audit_log