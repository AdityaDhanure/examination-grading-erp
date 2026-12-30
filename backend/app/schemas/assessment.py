from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ComponentUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    component_type: Literal[
        "INTERNAL",
        "EXTERNAL",
        "PRACTICAL",
        "PROJECT",
        "VIVA",
    ]

    maximum_marks: Decimal = Field(
        gt=0, max_digits=7, decimal_places=2
    )

    passing_marks: Decimal = Field(
        ge=0, max_digits=7, decimal_places=2
    )

    weightage: Decimal = Field(
        gt=0, le=100, max_digits=5, decimal_places=2
    )

    @model_validator(mode="after")
    def validate_marks(self):
        if self.passing_marks > self.maximum_marks:
            raise ValueError(
                "Passing marks cannot exceed maximum marks."
            )

        return self


class ComponentCreate(ComponentUpdate):
    examination_id: int = Field(gt=0)
    course_id: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=30)


class ComponentResponse(ORMResponse):
    id: int
    examination_id: int
    course_id: int
    code: str
    name: str
    component_type: str
    maximum_marks: Decimal
    passing_marks: Decimal
    weightage: Decimal


class MarkEntry(BaseModel):
    student_id: int = Field(gt=0)

    marks_obtained: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=7,
        decimal_places=2,
    )

    status: Literal[
        "PRESENT", "ABSENT", "PENDING"
    ] = "PRESENT"

    remarks: str | None = Field(
        default=None, max_length=500
    )

    @model_validator(mode="after")
    def validate_mark_status(self):

        if (
            self.status == "PRESENT"
            and self.marks_obtained is None
        ):
            raise ValueError(
                "Present students require numeric marks."
            )

        if (
            self.status != "PRESENT"
            and self.marks_obtained is not None
        ):
            raise ValueError(
                "Absent or pending students cannot have marks."
            )

        return self


class BulkMarksRequest(BaseModel):
    marks: list[MarkEntry] = Field(
        min_length=1, max_length=500
    )

    @model_validator(mode="after")
    def validate_unique_students(self):
        student_ids = [
            item.student_id for item in self.marks
        ]

        if len(student_ids) != len(set(student_ids)):
            raise ValueError(
                "Duplicate students in marks request."
            )

        return self


class MarkResponse(ORMResponse):
    id: int
    component_id: int
    student_id: int
    marks_obtained: Decimal | None
    status: str
    entered_by: int
    remarks: str | None


class SubmissionResponse(ORMResponse):
    id: int
    component_id: int
    faculty_id: int
    status: str
    submitted_at: datetime | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    review_remarks: str | None


class ReviewRequest(BaseModel):
    remarks: str | None = Field(
        default=None, max_length=1000
    )


class StudentAssessmentResponse(BaseModel):
    student_id: int
    full_name: str
    registration_number: str
    roll_number: str


class FacultyCourseResponse(BaseModel):
    assignment_id: int
    faculty_id: int
    course_id: int
    course_code: str
    course_name: str
    academic_term_id: int