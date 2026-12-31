from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class GradeBandCreate(BaseModel):
    letter_grade: str = Field(min_length=1, max_length=5)

    minimum_percentage: Decimal = Field(
        ge=0, le=100, decimal_places=2
    )

    maximum_percentage: Decimal = Field(
        ge=0, le=100, decimal_places=2
    )

    grade_point: Decimal = Field(
        ge=0, max_digits=5, decimal_places=2
    )

    is_passing: bool

    @model_validator(mode="after")
    def validate_range(self):

        if self.minimum_percentage >= self.maximum_percentage:
            raise ValueError("Invalid grade band range.")

        return self


class GradingSchemeCreate(BaseModel):
    programme_id: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=2, max_length=100)

    maximum_grade_point: Decimal = Field(
        default=Decimal("10"),
        gt=0,
        max_digits=5,
        decimal_places=2,
    )

    bands: list[GradeBandCreate] = Field(
        min_length=2, max_length=30
    )


class GradeBandResponse(ORMResponse):
    id: int
    letter_grade: str
    minimum_percentage: Decimal
    maximum_percentage: Decimal
    grade_point: Decimal
    is_passing: bool


class GradingSchemeResponse(ORMResponse):
    id: int
    programme_id: int
    code: str
    name: str
    maximum_grade_point: Decimal
    is_active: bool


class GradingSchemeDetailResponse(GradingSchemeResponse):
    bands: list[GradeBandResponse]


class ResultCalculate(BaseModel):
    student_id: int = Field(gt=0)
    examination_id: int = Field(gt=0)
    grading_scheme_id: int = Field(gt=0)


class ResultReview(BaseModel):
    remarks: str | None = Field(
        default=None, max_length=1000
    )


class CourseResultResponse(ORMResponse):
    id: int
    course_id: int
    grade_band_id: int | None
    percentage: Decimal
    letter_grade: str
    grade_point: Decimal
    credits: Decimal
    outcome: str


class CourseResultDetailResponse(CourseResultResponse):
    course_code: str
    course_name: str


class StudentResultResponse(ORMResponse):
    id: int
    student_id: int
    examination_id: int
    grading_scheme_id: int
    total_credits: Decimal
    earned_credits: Decimal
    sgpa: Decimal | None
    outcome: str
    status: str
    calculated_by: int
    approved_by: int | None
    published_by: int | None
    approved_at: datetime | None
    published_at: datetime | None
    remarks: str | None


class StudentResultDetailResponse(StudentResultResponse):
    student_name: str
    registration_number: str
    examination_name: str
    courses: list[CourseResultDetailResponse]