from datetime import datetime, date, time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class EligibilityRuleUpdate(BaseModel):
    minimum_attendance: Decimal = Field(ge=0, le=100)
    require_fee_clearance: bool = False
    require_registration: bool = True
    is_active: bool = True


class EligibilityRuleCreate(EligibilityRuleUpdate):
    examination_id: int = Field(gt=0)
    programme_id: int = Field(gt=0)


class EligibilityRuleResponse(ORMResponse):
    id: int
    examination_id: int
    programme_id: int
    minimum_attendance: Decimal
    require_fee_clearance: bool
    require_registration: bool
    is_active: bool


class EligibilityEvaluate(BaseModel):
    student_id: int = Field(gt=0)
    schedule_id: int = Field(gt=0)

    attendance_percentage: Decimal | None = Field(
        default=None, ge=0, le=100
    )

    fee_cleared: bool | None = None
    registration_completed: bool | None = None


class EligibilityResponse(ORMResponse):
    id: int
    student_id: int
    schedule_id: int
    rule_id: int
    attendance_percentage: Decimal | None
    fee_cleared: bool | None
    registration_completed: bool | None
    status: str
    reason: str | None
    evaluated_by: int | None
    evaluated_at: datetime | None


class HallTicketGenerate(BaseModel):
    student_id: int = Field(gt=0)
    examination_id: int = Field(gt=0)


class HallTicketItemResponse(BaseModel):
    schedule_id: int
    course_code: str
    course_name: str
    exam_date: date
    start_time: time
    end_time: time
    room_code: str
    building: str


class HallTicketResponse(ORMResponse):
    id: int
    ticket_number: str
    student_id: int
    examination_id: int
    issued_by: int
    issued_at: datetime
    status: str


class HallTicketDetailResponse(HallTicketResponse):
    student_name: str
    registration_number: str
    roll_number: str
    examination_name: str
    items: list[HallTicketItemResponse]