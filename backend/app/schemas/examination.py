from datetime import date, time
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class ExaminationCreate(BaseModel):
    academic_term_id: int = Field(gt=0)
    code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=150)

    exam_type: Literal[
        "MID_SEMESTER",
        "END_SEMESTER",
        "SUPPLEMENTARY",
    ]

    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self):

        if self.end_date < self.start_date:
            raise ValueError(
                "End date cannot precede start date."
            )

        return self


class ExaminationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    academic_term_id: int
    code: str
    name: str
    exam_type: str
    start_date: date
    end_date: date
    status: str
    created_by: int


class RoomCreate(BaseModel):
    room_code: str = Field(
        min_length=1,
        max_length=30,
    )

    building: str = Field(
        min_length=1,
        max_length=100,
    )

    capacity: int = Field(gt=0)


class RoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_code: str
    building: str
    capacity: int
    is_active: bool


class ScheduleCreate(BaseModel):
    course_id: int = Field(gt=0)
    room_id: int = Field(gt=0)

    exam_date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_times(self):

        if self.end_time <= self.start_time:
            raise ValueError(
                "End time must be after start time."
            )

        return self


class ScheduleUpdate(BaseModel):
    room_id: int = Field(gt=0)
    exam_date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_times(self):

        if self.end_time <= self.start_time:
            raise ValueError(
                "End time must be after start time."
            )

        return self


class ScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    examination_id: int
    course_id: int
    room_id: int
    exam_date: date
    start_time: time
    end_time: time
    status: str


class StudentScheduleResponse(ScheduleResponse):
    examination_name: str
    course_code: str
    course_name: str
    room_code: str
    building: str