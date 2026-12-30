from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DepartmentResponse(ORMResponse):
    id: int
    code: str
    name: str
    is_active: bool


class ProgrammeResponse(ORMResponse):
    id: int
    department_id: int
    code: str
    name: str
    duration_semesters: int
    is_active: bool


class AcademicTermResponse(ORMResponse):
    id: int
    academic_year: str
    term_number: int
    start_date: date
    end_date: date
    is_active: bool


class CourseResponse(ORMResponse):
    id: int
    programme_id: int
    code: str
    name: str
    credits: Decimal
    semester_number: int
    course_type: str
    is_active: bool


class StudentResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    programme_id: int
    registration_number: str
    roll_number: str
    current_semester: int
    is_active: bool


class FacultyResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    department_id: int
    employee_code: str
    designation: str
    is_active: bool


class EnrollmentResponse(ORMResponse):
    id: int
    student_id: int
    course_id: int
    academic_term_id: int
    status: str


class FacultyAssignmentResponse(ORMResponse):
    id: int
    faculty_id: int
    course_id: int
    academic_term_id: int
    is_active: bool