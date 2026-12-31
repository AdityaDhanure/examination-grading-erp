from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.academic import Student, Programme
from app.models.examination import Examination
from app.models.results import (
    GradingScheme,
    GradeBand,
    StudentResult,
    CourseResult,
)
from app.repositories.results import ResultRepository
from app.schemas.results import (
    GradingSchemeResponse,
    GradingSchemeDetailResponse,
    GradeBandResponse,
    StudentResultResponse,
    StudentResultDetailResponse,
    CourseResultResponse,
    CourseResultDetailResponse,
)
from app.utils.grading import (
    calculate_weighted_percentage,
    calculate_sgpa,
    determine_result,
)


class ResultError(Exception):

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class ResultService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = ResultRepository(db)

    def require_manager(self, actor):

        if actor.role.code not in {"ADMIN", "EXAM_CELL"}:
            raise ResultError(
                "Result administration access required.",
                403,
            )

    def get_result(self, result_id):
        result = self.repository.get(
            StudentResult, result_id
        )

        if result is None:
            raise ResultError("Result not found.", 404)

        return result

    def validate_bands(self, request):

        bands = sorted(
            request.bands,
            key=lambda band: band.minimum_percentage,
        )

        if bands[0].minimum_percentage != 0:
            raise ResultError(
                "Grade bands must start at zero."
            )

        if bands[-1].maximum_percentage != 100:
            raise ResultError(
                "Grade bands must end at 100."
            )

        previous_maximum = Decimal("0")
        letters = set()

        for band in bands:

            letter = band.letter_grade.strip().upper()

            if not letter or letter in letters:
                raise ResultError(
                    "Grade letters must be unique."
                )

            if letter == "AB":
                raise ResultError(
                    "AB is reserved for absent students."
                )

            if (
                band.minimum_percentage
                != previous_maximum
            ):
                raise ResultError(
                    "Grade bands contain gaps or overlaps."
                )

            if (
                band.grade_point
                > request.maximum_grade_point
            ):
                raise ResultError(
                    "Grade point exceeds scheme maximum."
                )

            if not band.is_passing and band.grade_point != 0:
                raise ResultError(
                    "Failing grade bands require zero grade points."
                )

            letters.add(letter)
            previous_maximum = band.maximum_percentage

        if not any(band.is_passing for band in bands):
            raise ResultError(
                "At least one passing grade is required."
            )

        if not any(not band.is_passing for band in bands):
            raise ResultError(
                "At least one failing grade is required."
            )

        return bands

    def create_scheme(self, request, actor):
        self.require_manager(actor)
        self.repository.lock()

        programme = self.repository.get(
            Programme, request.programme_id
        )

        if programme is None or not programme.is_active:
            raise ResultError("Invalid programme.")

        code = request.code.strip().upper()
        name = request.name.strip()

        if not code or not name:
            raise ResultError(
                "Scheme code and name are required."
            )

        if self.repository.find_scheme(
            programme.id, code
        ):
            raise ResultError(
                "Grading scheme already exists.", 409
            )

        bands = self.validate_bands(request)

        scheme = self.repository.add(
            GradingScheme(
                programme_id=programme.id,
                code=code,
                name=name,
                maximum_grade_point=(
                    request.maximum_grade_point
                ),
                is_active=True,
            )
        )

        for band in bands:

            values = band.model_dump()

            values["letter_grade"] = (
                band.letter_grade.strip().upper()
            )

            self.db.add(
                GradeBand(
                    grading_scheme_id=scheme.id,
                    **values,
                )
            )

        self.repository.audit(
            actor.id,
            "GRADING_SCHEME_CREATED",
            "GRADING_SCHEME",
            scheme.id,
        )

        self.db.commit()

        return self.scheme_details(scheme.id)

    def scheme_details(self, scheme_id):

        scheme = self.repository.get(
            GradingScheme, scheme_id
        )

        if scheme is None:
            raise ResultError(
                "Grading scheme not found.", 404
            )

        return GradingSchemeDetailResponse(
            **GradingSchemeResponse.model_validate(
                scheme
            ).model_dump(),
            bands=[
                GradeBandResponse.model_validate(band)
                for band in self.repository.grade_bands(
                    scheme.id
                )
            ],
        )

    def find_grade(self, percentage, bands):

        for band in bands:

            if (
                band.minimum_percentage
                <= percentage
                < band.maximum_percentage
            ):
                return band

            if (
                percentage == Decimal("100")
                and band.maximum_percentage == 100
            ):
                return band

        raise ResultError(
            "No grade band matches calculated percentage."
        )

    def calculate_course(
        self,
        student,
        examination,
        course,
        bands,
    ):
        components = self.repository.components(
            examination.id, course.id
        )

        if not components:
            raise ResultError(
                f"Assessment components missing for {course.code}.",
                409,
            )

        if sum(
            component.weightage
            for component in components
        ) != Decimal("100"):
            raise ResultError(
                f"Weightage must equal 100% for {course.code}.",
                409,
            )

        calculation_inputs = []
        absent = False
        component_failed = False

        for component in components:

            submission = self.repository.submission(
                component.id
            )

            if (
                submission is None
                or submission.status != "APPROVED"
            ):
                raise ResultError(
                    f"Marks are not approved for {course.code}.",
                    409,
                )

            mark = self.repository.student_mark(
                component.id, student.id
            )

            if (
                mark is None
                or mark.status not in {"PRESENT", "ABSENT"}
            ):
                raise ResultError(
                    f"Incomplete marks for {course.code}.",
                    409,
                )

            if mark.status == "ABSENT":
                absent = True
                obtained = Decimal("0")

            else:
                obtained = mark.marks_obtained

                if obtained is None:
                    raise ResultError(
                        "Numeric marks are missing.", 409
                    )

                if obtained < component.passing_marks:
                    component_failed = True

            calculation_inputs.append({
                "marks_obtained": obtained,
                "maximum_marks": component.maximum_marks,
                "weightage": component.weightage,
            })

        try:
            percentage = calculate_weighted_percentage(
                calculation_inputs
            )

        except ValueError as exc:
            raise ResultError(str(exc), 409) from None

        band = self.find_grade(percentage, bands)

        if absent:
            return {
                "course_id": course.id,
                "grade_band_id": None,
                "percentage": percentage,
                "letter_grade": "AB",
                "grade_point": Decimal("0"),
                "credits": course.credits,
                "outcome": "ABSENT",
            }

        if component_failed or not band.is_passing:

            failing_band = next(
                item for item in bands
                if not item.is_passing
            )

            return {
                "course_id": course.id,
                "grade_band_id": failing_band.id,
                "percentage": percentage,
                "letter_grade": failing_band.letter_grade,
                "grade_point": Decimal("0"),
                "credits": course.credits,
                "outcome": "FAIL",
            }

        return {
            "course_id": course.id,
            "grade_band_id": band.id,
            "percentage": percentage,
            "letter_grade": band.letter_grade,
            "grade_point": band.grade_point,
            "credits": course.credits,
            "outcome": "PASS",
        }

    def calculate_result(self, request, actor):
        self.require_manager(actor)
        self.repository.lock()

        student = self.repository.get(
            Student, request.student_id
        )

        if student is None:
            raise ResultError("Student not found.", 404)

        user = self.repository.get(User, student.user_id)

        if not student.is_active or not user or not user.is_active:
            raise ResultError("Student is inactive.")

        examination = self.repository.get(
            Examination, request.examination_id
        )

        if examination is None:
            raise ResultError(
                "Examination not found.", 404
            )

        if examination.status not in {
            "PUBLISHED", "COMPLETED"
        }:
            raise ResultError(
                "Examination must be published.", 409
            )

        scheme = self.repository.get(
            GradingScheme, request.grading_scheme_id
        )

        if (
            scheme is None
            or not scheme.is_active
            or scheme.programme_id != student.programme_id
        ):
            raise ResultError(
                "Invalid grading scheme for student programme."
            )

        result = self.repository.find_result(
            student.id, examination.id
        )

        if result and result.status not in {
            "DRAFT", "RETURNED"
        }:
            raise ResultError(
                "Result is locked against recalculation.", 409
            )

        courses = self.repository.applicable_courses(
            student.id,
            examination.id,
            examination.academic_term_id,
        )

        if not courses:
            raise ResultError(
                "No applicable courses found.", 409
            )

        bands = self.repository.grade_bands(scheme.id)

        if not bands:
            raise ResultError(
                "Grading scheme has no grade bands.", 409
            )

        calculated_courses = [
            self.calculate_course(
                student,
                examination,
                course,
                bands,
            )
            for course in courses
        ]

        total_credits = sum(
            course["credits"]
            for course in calculated_courses
        )

        earned_credits = sum(
            (
                course["credits"]
                for course in calculated_courses
                if course["outcome"] == "PASS"
            ),
            Decimal("0"),
        )

        sgpa = calculate_sgpa(calculated_courses)
        outcome = determine_result(calculated_courses)

        if result is None:

            result = self.repository.add(
                StudentResult(
                    student_id=student.id,
                    examination_id=examination.id,
                    grading_scheme_id=scheme.id,
                    calculated_by=actor.id,
                    status="DRAFT",
                )
            )

        else:

            self.db.execute(
                delete(CourseResult).where(
                    CourseResult.student_result_id
                    == result.id
                )
            )

        result.grading_scheme_id = scheme.id
        result.total_credits = total_credits
        result.earned_credits = earned_credits
        result.sgpa = sgpa
        result.outcome = outcome
        result.status = "DRAFT"
        result.calculated_by = actor.id
        result.approved_by = None
        result.approved_at = None
        result.published_by = None
        result.published_at = None
        result.remarks = None

        for course in calculated_courses:

            self.db.add(
                CourseResult(
                    student_result_id=result.id,
                    **course,
                )
            )

        self.repository.audit(
            actor.id,
            "RESULT_CALCULATED",
            "STUDENT_RESULT",
            result.id,
            {
                "sgpa": str(sgpa),
                "outcome": outcome,
                "course_count": len(calculated_courses),
            },
        )

        self.db.commit()

        return self.result_details(result.id)

    def transition_result(
        self,
        result_id,
        actor,
        action,
        remarks=None,
    ):
        self.require_manager(actor)
        self.repository.lock()

        result = self.get_result(result_id)

        transitions = {
            "submit": ("DRAFT", "UNDER_REVIEW"),
            "approve": ("UNDER_REVIEW", "APPROVED"),
            "return": ("UNDER_REVIEW", "RETURNED"),
            "publish": ("APPROVED", "PUBLISHED"),
        }

        expected, target = transitions[action]

        if result.status != expected:
            raise ResultError(
                f"Result must be {expected} for this operation.",
                409,
            )

        remarks = remarks.strip() if remarks else None

        if action == "return" and not remarks:
            raise ResultError(
                "Remarks are required when returning results."
            )

        result.status = target

        if remarks is not None:
            result.remarks = remarks

        now = datetime.now(timezone.utc)

        if action == "approve":
            result.approved_by = actor.id
            result.approved_at = now

        if action == "publish":
            result.published_by = actor.id
            result.published_at = now

        self.repository.audit(
            actor.id,
            f"RESULT_{target}",
            "STUDENT_RESULT",
            result.id,
            {"remarks": remarks},
        )

        self.db.commit()

        return result

    def result_details(self, result_id):

        result = self.get_result(result_id)

        student = self.repository.get(
            Student, result.student_id
        )

        user = self.repository.get(
            User, student.user_id
        )

        examination = self.repository.get(
            Examination, result.examination_id
        )

        courses = [
            CourseResultDetailResponse(
                **CourseResultResponse.model_validate(
                    record
                ).model_dump(),
                course_code=course.code,
                course_name=course.name,
            )
            for record, course
            in self.repository.course_results(result.id)
        ]

        return StudentResultDetailResponse(
            **StudentResultResponse.model_validate(
                result
            ).model_dump(),
            student_name=user.full_name,
            registration_number=student.registration_number,
            examination_name=examination.name,
            courses=courses,
        )