"""Administrative operations; all permission checks are server-side."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator
from sqlalchemy import select

from app.models.auth import User, AuditLog
from app.security.dependencies import AdminUser
from app.security.password import hash_password, verify_password
from app.routers.examination import DatabaseSession, ExamUser, execute_operation
from app.repositories.examination import ExaminationRepository
from app.services.examination import ExaminationService
from app.services.administration import save_academic, completeness, reopen_examination

router = APIRouter(prefix="/api/v1", tags=["Administrative Controls"])

class ResetPasswordRequest(BaseModel):
    new_password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value):
        if not value.get_secret_value().strip():
            raise ValueError("Password cannot contain only whitespace.")
        return value

class ReopenRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Provide a reason for reopening.")
        return value

@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: int, payload: dict, current_user: AdminUser, db: DatabaseSession):
    try:
        request = ResetPasswordRequest.model_validate(payload)
    except ValidationError:
        raise HTTPException(422, "New password must be 12–128 characters and not whitespace-only.") from None
    if user_id == current_user.id:
        raise HTTPException(400, "Use Change Password for your own account.")
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise HTTPException(404, "User not found.")
    if user.role.code == "ADMIN":
        raise HTTPException(403, "Another administrator's password cannot be reset here.")
    password = request.new_password.get_secret_value()
    if verify_password(password, user.password_hash):
        raise HTTPException(400, "Choose a different password.")
    user.password_hash = hash_password(password)
    db.add(AuditLog(user_id=current_user.id, action="PASSWORD_RESET", entity_type="USER", entity_id=user.id))
    db.commit()
    return {"message": "Password reset successfully. Existing sessions require login again."}

@router.post("/academic/{resource}", status_code=201)
def create_record(resource: str, payload: dict, current_user: AdminUser, db: DatabaseSession):
    return save_academic(db, resource, payload, current_user)

@router.patch("/academic/{resource}/{identity}")
def edit_record(resource: str, identity: int, payload: dict, current_user: AdminUser, db: DatabaseSession):
    return save_academic(db, resource, payload, current_user, identity)

@router.get("/examinations/{examination_id}/completeness")
def check_completeness(examination_id: int, current_user: ExamUser, db: DatabaseSession):
    examination = execute_operation(db, lambda: ExaminationService(db).get_examination(examination_id))
    return completeness(db, examination)

@router.post("/examinations/{examination_id}/reopen")
def reopen(examination_id: int, request: ReopenRequest, current_user: ExamUser, db: DatabaseSession):
    ExaminationRepository(db).lock_scheduling()
    examination = execute_operation(db, lambda: ExaminationService(db).get_examination(examination_id))
    return reopen_examination(db, examination, current_user, request.reason)
