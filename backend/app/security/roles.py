from enum import StrEnum


class RoleCode(StrEnum):
    ADMIN = "ADMIN"
    EXAM_CELL = "EXAM_CELL"
    FACULTY = "FACULTY"
    STUDENT = "STUDENT"


DEFAULT_ROLES = (
    {
        "code": RoleCode.ADMIN.value,
        "name": "System Administrator",
        "description": (
            "Manages users, roles and academic master data."
        ),
    },
    {
        "code": RoleCode.EXAM_CELL.value,
        "name": "Examination Cell",
        "description": (
            "Manages examinations, eligibility, hall tickets "
            "and result processing."
        ),
    },
    {
        "code": RoleCode.FACULTY.value,
        "name": "Faculty Member",
        "description": (
            "Manages assigned course assessments and marks."
        ),
    },
    {
        "code": RoleCode.STUDENT.value,
        "name": "Student",
        "description": (
            "Views personal examination schedules, hall tickets "
            "and published results."
        ),
    },
)