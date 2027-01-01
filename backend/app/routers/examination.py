from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.auth import User
from app.models.academic import (
    Student,
    Course,
    CourseEnrollment,
)
from app.models.examination import (
    Examination,
    ExaminationRoom,
    ExaminationSchedule,
)
from app.schemas.examination import (
    ExaminationCreate,
    ExaminationResponse,
    RoomCreate,
    RoomResponse,
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleResponse,
    StudentScheduleResponse,
)
from app.security.dependencies import CurrentUser
from app.repositories.examination import (
    ExaminationRepository,
)
from app.services.examination import (
    ExaminationService,
    ExaminationError,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Examination Planning"],
)

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


def require_exam_access(
    current_user: CurrentUser,
) -> User:

    if current_user.role.code not in {
        "ADMIN",
        "EXAM_CELL",
    }:
        raise HTTPException(
            status_code=403,
            detail="Examination administration access required.",
        )

    return current_user


ExamUser = Annotated[
    User,
    Depends(require_exam_access),
]


def execute_operation(db, operation):

    try:
        return operation()

    except ExaminationError as exc:
        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None


@router.post(
    "/examinations",
    response_model=ExaminationResponse,
    status_code=201,
)
def create_examination(
    request: ExaminationCreate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .create_examination(request, current_user),
    )


@router.get(
    "/examinations",
    response_model=list[ExaminationResponse],
)
def list_examinations(
    current_user: ExamUser,
    db: DatabaseSession,
    academic_term_id: int | None = None,
):
    return ExaminationRepository(db).list_examinations(
        academic_term_id
    )


@router.get(
    "/examinations/{examination_id}",
    response_model=ExaminationResponse,
)
def get_examination(
    examination_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .get_examination(examination_id),
    )


@router.post(
    "/examination-rooms",
    response_model=RoomResponse,
    status_code=201,
)
def create_room(
    request: RoomCreate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .create_room(request, current_user),
    )


@router.get(
    "/examination-rooms",
    response_model=list[RoomResponse],
)
def list_rooms(
    current_user: ExamUser,
    db: DatabaseSession,
):
    return ExaminationRepository(db).list_rooms()


@router.post(
    "/examinations/{examination_id}/schedules",
    response_model=ScheduleResponse,
    status_code=201,
)
def create_schedule(
    examination_id: int,
    request: ScheduleCreate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .create_schedule(
            examination_id,
            request,
            current_user,
        ),
    )


@router.get(
    "/examinations/{examination_id}/schedules",
    response_model=list[ScheduleResponse],
)
def list_schedules(
    examination_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    def operation():
        ExaminationService(db).get_examination(
            examination_id
        )

        return ExaminationRepository(db).list_schedules(
            examination_id
        )

    return execute_operation(db, operation)


@router.patch(
    "/examination-schedules/{schedule_id}",
    response_model=ScheduleResponse,
)
def update_schedule(
    schedule_id: int,
    request: ScheduleUpdate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .update_schedule(
            schedule_id,
            request,
            current_user,
        ),
    )


@router.post(
    "/examinations/{examination_id}/publish",
    response_model=ExaminationResponse,
)
def publish_examination(
    examination_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
    require_complete: bool = False,
):
    return execute_operation(
        db,
        lambda: ExaminationService(db)
        .publish_examination(
            examination_id,
            current_user,
            require_complete=require_complete,
        ),
    )


@router.get(
    "/student/examination-schedules",
    response_model=list[StudentScheduleResponse],
)
def student_schedules(
    current_user: CurrentUser,
    db: DatabaseSession,
):

    if current_user.role.code != "STUDENT":
        raise HTTPException(
            status_code=403,
            detail="Student access required.",
        )

    student = db.scalar(
        select(Student).where(
            Student.user_id == current_user.id,
            Student.is_active.is_(True),
        )
    )

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found.",
        )

    query = (
        select(
            ExaminationSchedule,
            Examination.name,
            Course.code,
            Course.name,
            ExaminationRoom.room_code,
            ExaminationRoom.building,
        )
        .join(
            Examination,
            Examination.id
            == ExaminationSchedule.examination_id,
        )
        .join(
            Course,
            Course.id
            == ExaminationSchedule.course_id,
        )
        .join(
            ExaminationRoom,
            ExaminationRoom.id
            == ExaminationSchedule.room_id,
        )
        .join(
            CourseEnrollment,
            (
                CourseEnrollment.course_id
                == ExaminationSchedule.course_id
            )
            & (
                CourseEnrollment.academic_term_id
                == Examination.academic_term_id
            ),
        )
        .where(
            CourseEnrollment.student_id == student.id,
            CourseEnrollment.status == "ENROLLED",
            Examination.status == "PUBLISHED",
            ExaminationSchedule.status == "SCHEDULED",
        )
        .order_by(
            ExaminationSchedule.exam_date,
            ExaminationSchedule.start_time,
        )
    )

    records = db.execute(query).all()

    return [
        StudentScheduleResponse(
            **ScheduleResponse.model_validate(
                schedule
            ).model_dump(),
            examination_name=exam_name,
            course_code=course_code,
            course_name=course_name,
            room_code=room_code,
            building=building,
        )
        for (
            schedule,
            exam_name,
            course_code,
            course_name,
            room_code,
            building,
        ) in records
    ]