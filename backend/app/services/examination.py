from sqlalchemy.orm import Session

from app.models.examination import (
    Examination,
    ExaminationRoom,
    ExaminationSchedule,
)
from app.repositories.examination import (
    ExaminationRepository,
)


class ExaminationError(Exception):

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class ExaminationService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = ExaminationRepository(db)

    def get_examination(self, examination_id):
        examination = self.repository.get_examination(
            examination_id
        )

        if examination is None:
            raise ExaminationError(
                "Examination not found.",
                404,
            )

        return examination

    def create_examination(self, request, actor):

        self.repository.lock_scheduling()

        term = self.repository.get_term(
            request.academic_term_id
        )

        if term is None or not term.is_active:
            raise ExaminationError(
                "Invalid or inactive academic term."
            )

        if (
            request.start_date < term.start_date
            or request.end_date > term.end_date
        ):
            raise ExaminationError(
                "Examination dates must be within "
                "the academic term."
            )

        code = request.code.strip().upper()
        name = request.name.strip()

        if not code or not name:
            raise ExaminationError(
                "Examination code and name are required."
            )

        if self.repository.find_examination(
            term.id,
            code,
        ):
            raise ExaminationError(
                "Examination code already exists.",
                409,
            )

        examination = self.repository.add(
            Examination(
                academic_term_id=term.id,
                code=code,
                name=name,
                exam_type=request.exam_type,
                start_date=request.start_date,
                end_date=request.end_date,
                status="DRAFT",
                created_by=actor.id,
            )
        )

        self.repository.audit(
            actor.id,
            "EXAMINATION_CREATED",
            "EXAMINATION",
            examination.id,
        )

        self.db.commit()

        return examination

    def create_room(self, request, actor):

        self.repository.lock_scheduling()

        room_code = request.room_code.strip().upper()
        building = request.building.strip()

        if not room_code or not building:
            raise ExaminationError(
                "Room code and building are required."
            )

        if self.repository.find_room(room_code):
            raise ExaminationError(
                "Room code already exists.",
                409,
            )

        room = self.repository.add(
            ExaminationRoom(
                room_code=room_code,
                building=building,
                capacity=request.capacity,
                is_active=True,
            )
        )

        self.repository.audit(
            actor.id,
            "EXAMINATION_ROOM_CREATED",
            "EXAMINATION_ROOM",
            room.id,
        )

        self.db.commit()

        return room

    def validate_schedule(
        self,
        examination,
        course_id,
        request,
        exclude_schedule_id=None,
    ):

        if examination.status not in {
            "DRAFT",
            "SCHEDULED",
        }:
            raise ExaminationError(
                "This examination cannot be modified.",
                409,
            )

        course = self.repository.get_course(course_id)

        if course is None or not course.is_active:
            raise ExaminationError(
                "Invalid or inactive course."
            )

        room = self.repository.get_room(request.room_id)

        if room is None or not room.is_active:
            raise ExaminationError(
                "Invalid or inactive examination room."
            )

        if not (
            examination.start_date
            <= request.exam_date
            <= examination.end_date
        ):
            raise ExaminationError(
                "Schedule date must be within "
                "the examination period."
            )

        if (
            request.start_time.tzinfo is not None
            or request.end_time.tzinfo is not None
        ):
            raise ExaminationError(
                "Use local examination times "
                "without timezone offsets."
            )

        if request.end_time <= request.start_time:
            raise ExaminationError(
                "End time must be after start time."
            )

        students = self.repository.enrolled_student_ids(
            course_id,
            examination.academic_term_id,
        )

        if not students:
            raise ExaminationError(
                "No active students enrolled "
                "for this course in the academic term."
            )

        if len(students) > room.capacity:
            raise ExaminationError(
                f"Room capacity is insufficient. "
                f"Required: {len(students)}, "
                f"available: {room.capacity}."
            )

        overlapping = (
            self.repository.overlapping_schedules(
                request.exam_date,
                request.start_time,
                request.end_time,
                exclude_schedule_id,
            )
        )

        for existing, existing_term_id in overlapping:

            if existing.room_id == room.id:
                raise ExaminationError(
                    "Examination room time conflict.",
                    409,
                )

            existing_students = (
                self.repository.enrolled_student_ids(
                    existing.course_id,
                    existing_term_id,
                )
            )

            if students.intersection(existing_students):
                raise ExaminationError(
                    "Student examination timetable conflict.",
                    409,
                )

    def create_schedule(
        self,
        examination_id,
        request,
        actor,
    ):

        self.repository.lock_scheduling()

        examination = self.get_examination(
            examination_id
        )

        if self.repository.find_course_schedule(
            examination_id,
            request.course_id,
        ):
            raise ExaminationError(
                "Course examination is already scheduled.",
                409,
            )

        self.validate_schedule(
            examination,
            request.course_id,
            request,
        )

        schedule = self.repository.add(
            ExaminationSchedule(
                examination_id=examination.id,
                course_id=request.course_id,
                room_id=request.room_id,
                exam_date=request.exam_date,
                start_time=request.start_time,
                end_time=request.end_time,
                status="SCHEDULED",
            )
        )

        examination.status = "SCHEDULED"

        self.repository.audit(
            actor.id,
            "EXAMINATION_SCHEDULE_CREATED",
            "EXAMINATION_SCHEDULE",
            schedule.id,
        )

        self.db.commit()

        return schedule

    def update_schedule(
        self,
        schedule_id,
        request,
        actor,
    ):

        self.repository.lock_scheduling()

        schedule = self.repository.get_schedule(
            schedule_id
        )

        if schedule is None:
            raise ExaminationError(
                "Examination schedule not found.",
                404,
            )

        if schedule.status != "SCHEDULED":
            raise ExaminationError(
                "This schedule cannot be modified.",
                409,
            )

        examination = self.get_examination(
            schedule.examination_id
        )

        from app.services.administration import ensure_schedule_editable
        ensure_schedule_editable(self.db, schedule)

        self.validate_schedule(
            examination,
            schedule.course_id,
            request,
            exclude_schedule_id=schedule.id,
        )

        schedule.room_id = request.room_id
        schedule.exam_date = request.exam_date
        schedule.start_time = request.start_time
        schedule.end_time = request.end_time

        self.repository.audit(
            actor.id,
            "EXAMINATION_SCHEDULE_UPDATED",
            "EXAMINATION_SCHEDULE",
            schedule.id,
        )

        self.db.commit()

        return schedule

    def publish_examination(
        self,
        examination_id,
        actor,
        require_complete=False,
    ):

        self.repository.lock_scheduling()

        examination = self.get_examination(
            examination_id
        )

        if examination.status != "SCHEDULED":
            raise ExaminationError(
                "Only scheduled examinations "
                "can be published.",
                409,
            )

        from app.services.administration import completeness, was_reopened

        if require_complete or was_reopened(self.db, examination.id):
            report = completeness(self.db, examination)
            if not report["complete"]:
                missing = ", ".join(course["code"] for course in report["missing_courses"])
                raise ExaminationError(
                    "Timetable is incomplete. Missing courses: " + (missing or "No active enrolled courses."),
                    409,
                )

        schedules = [
            schedule
            for schedule in
            self.repository.list_schedules(examination.id)
            if schedule.status == "SCHEDULED"
        ]

        if not schedules:
            raise ExaminationError(
                "No examination schedules available."
            )

        for schedule in schedules:
            self.validate_schedule(
                examination,
                schedule.course_id,
                schedule,
                exclude_schedule_id=schedule.id,
            )

        examination.status = "PUBLISHED"

        self.repository.audit(
            actor.id,
            "EXAMINATION_PUBLISHED",
            "EXAMINATION",
            examination.id,
        )

        self.db.commit()

        return examination