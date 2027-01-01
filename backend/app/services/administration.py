"""Controlled master-data and timetable administration."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

import app.models  # register all table metadata
from app.database.base import Base
from app.models.auth import AuditLog, User
from app.models.academic import (
    Department, Programme, AcademicTerm, Course, Student, Faculty,
    CourseEnrollment, FacultyAssignment,
)
from app.models.examination import Examination, ExaminationSchedule
from app.repositories.examination import ExaminationRepository
from app.services.examination import ExaminationError

PositiveID = Annotated[int, Field(gt=0)]
Code = Annotated[str, Field(min_length=1, max_length=30)]
Name = Annotated[str, Field(min_length=1, max_length=150)]

class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class DepartmentInput(Input):
    code: str = Field(min_length=1, max_length=20)
    name: Name
    is_active: bool = True

class ProgrammeInput(Input):
    department_id: PositiveID
    code: Code
    name: Name
    duration_semesters: int = Field(gt=0, le=24)
    is_active: bool = True

class TermInput(Input):
    academic_year: str = Field(pattern=r"^\d{4}-(?:\d{2}|\d{4})$")
    term_number: Literal[1, 2]
    start_date: date
    end_date: date
    is_active: bool = True

    @model_validator(mode="after")
    def dates(self):
        first, last = self.academic_year.split("-")
        start, end = int(first), int(last)
        expected = (start + 1) % 100 if len(last) == 2 else start + 1
        if end != expected:
            raise ValueError("Academic year must contain consecutive years.")
        if self.end_date < self.start_date:
            raise ValueError("End date must not precede start date.")
        return self

class CourseInput(Input):
    programme_id: PositiveID
    code: Code
    name: Name
    credits: Decimal = Field(gt=0, max_digits=5, decimal_places=2)
    semester_number: int = Field(gt=0, le=24)
    course_type: Literal["THEORY", "PRACTICAL", "PROJECT"]
    is_active: bool = True

class StudentInput(Input):
    user_id: PositiveID
    programme_id: PositiveID
    registration_number: Code
    roll_number: Code
    admission_year: int = Field(ge=1900, le=2200)
    current_semester: int = Field(gt=0, le=24)
    is_active: bool = True

class FacultyInput(Input):
    user_id: PositiveID
    department_id: PositiveID
    employee_code: Code
    designation: str = Field(min_length=1, max_length=100)
    is_active: bool = True

class EnrollmentInput(Input):
    student_id: PositiveID
    course_id: PositiveID
    academic_term_id: PositiveID
    status: Literal["ENROLLED", "COMPLETED", "WITHDRAWN"] = "ENROLLED"

class AssignmentInput(Input):
    faculty_id: PositiveID
    course_id: PositiveID
    academic_term_id: PositiveID
    is_active: bool = True

# Foreign-key identities and historical credits are deliberately not editable.
RESOURCES = {
    "departments": (Department, DepartmentInput, {"code", "name", "is_active"}),
    "programmes": (Programme, ProgrammeInput, {"code", "name", "is_active"}),
    "terms": (AcademicTerm, TermInput, {"start_date", "end_date", "is_active"}),
    "courses": (Course, CourseInput, {"code", "name", "is_active"}),
    "students": (Student, StudentInput, {"roll_number", "registration_number", "current_semester", "is_active"}),
    "faculty": (Faculty, FacultyInput, {"designation", "employee_code", "is_active"}),
    "enrollments": (CourseEnrollment, EnrollmentInput, {"status"}),
    "faculty-assignments": (FacultyAssignment, AssignmentInput, {"is_active"}),
}

def error(message, status=409):
    raise HTTPException(status_code=status, detail=message)

def exists(db, table, *criteria):
    return db.scalar(select(1).select_from(table).where(*criteria).limit(1)) is not None

def table(name):
    return Base.metadata.tables[name]

def record(db, model, identity, active=False):
    value = db.get(model, identity)
    if value is None or (active and not value.is_active):
        error(f"Invalid or inactive {model.__tablename__} record: {identity}.", 400)
    return value

def course_has_work(db, course_id, term_id=None):
    exam = table("examinations")
    for name in ("examination_schedules", "assessment_components"):
        item = table(name)
        stmt = select(1).select_from(item.join(exam, item.c.examination_id == exam.c.id)).where(item.c.course_id == course_id)
        if term_id is not None:
            stmt = stmt.where(exam.c.academic_term_id == term_id)
        if db.scalar(stmt.limit(1)) is not None:
            return True
    return False

def validate_links(db, resource, data, creating):
    enabled = data.get("is_active", True)
    if resource == "programmes":
        record(db, Department, data["department_id"], enabled)
    elif resource == "courses":
        programme = record(db, Programme, data["programme_id"], enabled)
        if data["semester_number"] > programme.duration_semesters:
            error("Course semester exceeds programme duration.", 400)
    elif resource in {"students", "faculty"}:
        role = "STUDENT" if resource == "students" else "FACULTY"
        user = record(db, User, data["user_id"], enabled)
        if user.role.code != role:
            error(f"Select a user with the {role} role.", 400)
        if role == "STUDENT":
            programme = record(db, Programme, data["programme_id"], enabled)
            if data["current_semester"] > programme.duration_semesters:
                error("Student semester exceeds programme duration.", 400)
        else:
            record(db, Department, data["department_id"], enabled)
    elif resource == "enrollments":
        enabled = data["status"] == "ENROLLED"
        student = record(db, Student, data["student_id"], enabled)
        course = record(db, Course, data["course_id"], enabled)
        record(db, AcademicTerm, data["academic_term_id"], enabled)
        if student.programme_id != course.programme_id:
            error("Student and course must belong to the same programme.", 400)
        if enabled and creating and student.current_semester != course.semester_number:
            error("Course must match the student's current semester.", 400)
        if course_has_work(db, course.id, data["academic_term_id"]):
            error("Enrollment is locked once scheduling or assessment begins.")
        if exists(db, Examination, Examination.academic_term_id == data["academic_term_id"], Examination.status.in_(["PUBLISHED", "COMPLETED"])):
            error("Enrollment is locked while published/completed examinations exist for this term.")
    elif resource == "faculty-assignments":
        faculty = record(db, Faculty, data["faculty_id"], enabled)
        course = record(db, Course, data["course_id"], enabled)
        record(db, AcademicTerm, data["academic_term_id"], enabled)
        programme = record(db, Programme, course.programme_id, enabled)
        if faculty.department_id != programme.department_id:
            error("Faculty and course must belong to the same department.", 400)
        if not enabled and course_has_work(db, course.id, data["academic_term_id"]):
            error("Assignment cannot be deactivated after scheduling or assessment begins.")

def protect_update(db, resource, row, changed):
    if resource == "terms" and changed.intersection({"start_date", "end_date", "is_active"}):
        if exists(db, Examination, Examination.academic_term_id == row.id):
            error("Academic term is locked once examinations exist.")
        if "is_active" in changed and row.is_active and (
            exists(db, CourseEnrollment, CourseEnrollment.academic_term_id == row.id, CourseEnrollment.status == "ENROLLED")
            or exists(db, FacultyAssignment, FacultyAssignment.academic_term_id == row.id, FacultyAssignment.is_active.is_(True))
        ):
            error("Term has active enrollments or faculty assignments.")
    if "is_active" not in changed or not row.is_active:
        return
    blockers = {
        "departments": [(Programme, Programme.department_id, Programme.is_active.is_(True)), (Faculty, Faculty.department_id, Faculty.is_active.is_(True))],
        "programmes": [(Course, Course.programme_id, Course.is_active.is_(True)), (Student, Student.programme_id, Student.is_active.is_(True))],
        "courses": [(CourseEnrollment, CourseEnrollment.course_id, CourseEnrollment.status == "ENROLLED"), (FacultyAssignment, FacultyAssignment.course_id, FacultyAssignment.is_active.is_(True))],
        "students": [(CourseEnrollment, CourseEnrollment.student_id, CourseEnrollment.status == "ENROLLED")],
        "faculty": [(FacultyAssignment, FacultyAssignment.faculty_id, FacultyAssignment.is_active.is_(True))],
    }
    for model, fk, condition in blockers.get(resource, []):
        if exists(db, model, fk == row.id, condition):
            error("Deactivate dependent active records first.")
    if resource == "courses" and course_has_work(db, row.id):
        error("Course has examination or assessment history.")

def save_academic(db, resource, payload, actor, identity=None):
    if resource not in RESOURCES:
        error("Unknown academic resource.", 404)
    model, schema, editable = RESOURCES[resource]
    ExaminationRepository(db).lock_scheduling()
    row = None if identity is None else record(db, model, identity)
    if row is not None and (not payload or set(payload) - editable):
        error("Only editable fields may be updated.", 400)
    values = dict(payload) if row is None else {
        **{key: getattr(row, key) for key in schema.model_fields}, **payload
    }
    try:
        data = schema.model_validate(values).model_dump()
    except ValidationError as exc:
        # Do not return submitted input values.
        detail = "; ".join(".".join(map(str, entry["loc"])) + ": " + entry["msg"] for entry in exc.errors())
        error(detail, 422)
    for key in ("code", "registration_number", "employee_code"):
        if key in data:
            data[key] = data[key].upper()
    changed = set(data) if row is None else {key for key in data if data[key] != getattr(row, key)}
    if not changed and row is not None:
        return {"id": row.id, "message": "No changes required."}
    if row is not None:
        protect_update(db, resource, row, changed)
    validate_links(db, resource, data, row is None)
    try:
        action = "ACADEMIC_RECORD_CREATED" if row is None else "ACADEMIC_RECORD_UPDATED"
        if row is None:
            row = model(**data)
            db.add(row)
        else:
            for key in changed:
                setattr(row, key, data[key])
        db.flush()
        db.add(AuditLog(user_id=actor.id, action=action, entity_type=model.__tablename__, entity_id=row.id, details={"fields": sorted(changed)}))
        identity = row.id
        db.commit()
        return {"id": identity, "message": "Academic record saved."}
    except IntegrityError:
        db.rollback()
        error("A duplicate record or database constraint prevents this change.")

def completeness(db, examination):
    expected = db.execute(
        select(Course.id, Course.code, Course.name)
        .join(CourseEnrollment, CourseEnrollment.course_id == Course.id)
        .join(Student, Student.id == CourseEnrollment.student_id)
        .where(CourseEnrollment.academic_term_id == examination.academic_term_id,
               CourseEnrollment.status == "ENROLLED", Student.is_active.is_(True),
               Course.is_active.is_(True))
        .distinct().order_by(Course.code)
    ).all()
    scheduled = set(db.scalars(select(ExaminationSchedule.course_id).where(
        ExaminationSchedule.examination_id == examination.id,
        ExaminationSchedule.status == "SCHEDULED",
    )))
    missing = [{"id": c.id, "code": c.code, "name": c.name} for c in expected if c.id not in scheduled]
    return {"expected_count": len(expected), "scheduled_count": len(scheduled), "missing_courses": missing, "complete": bool(expected) and not missing}

def was_reopened(db, examination_id):
    return exists(db, AuditLog, AuditLog.action == "EXAMINATION_REOPENED", AuditLog.entity_type == "EXAMINATION", AuditLog.entity_id == examination_id)

def ensure_schedule_editable(db, schedule):
    eligibility = table("student_eligibility")
    component = table("assessment_components")
    if (exists(db, eligibility, eligibility.c.schedule_id == schedule.id)
        or exists(db, component, component.c.examination_id == schedule.examination_id, component.c.course_id == schedule.course_id)):
        raise ExaminationError("Existing schedule is locked by eligibility or assessment records.", 409)

def reopen_examination(db, examination, actor, reason):
    # Caller acquires scheduling lock BEFORE loading examination.
    if examination.status != "PUBLISHED":
        error("Only a published timetable can be reopened.")
    for name in ("hall_tickets", "student_results"):
        downstream = table(name)
        if exists(db, downstream, downstream.c.examination_id == examination.id):
            error(f"Cannot reopen: existing {name.replace('_', ' ')} must be resolved through their own workflow.")
    examination.status = "SCHEDULED"
    db.add(AuditLog(user_id=actor.id, action="EXAMINATION_REOPENED", entity_type="EXAMINATION", entity_id=examination.id, details={"reason": reason}))
    db.commit()
    return {"id": examination.id, "status": examination.status, "message": "Timetable reopened. Add missing courses before republishing."}
