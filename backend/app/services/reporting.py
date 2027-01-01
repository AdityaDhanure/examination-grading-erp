"""Read-only aggregate reports and paginated audit history."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, time, timezone
import csv
import io

from sqlalchemy import String, and_, cast, func, or_, select

import app.models  # register all models
from app.database.base import Base


def t(name):
    return Base.metadata.tables[name]


def count(db, name, *conditions):
    return int(db.scalar(select(func.count()).select_from(t(name)).where(*conditions)) or 0)


def percentage(numerator, denominator):
    if not denominator:
        return None
    return float((Decimal(numerator) * 100 / Decimal(denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def examination_report(db, examination):
    """Count current active enrolled student/course pairs, and published result rows."""
    exam_id = examination.id
    schedule = t("examination_schedules")
    course = t("courses")
    enrollment = t("course_enrollments")
    student = t("students")
    eligibility = t("student_eligibility")
    scheduled_filter = and_(schedule.c.examination_id == exam_id, schedule.c.status != "CANCELLED")
    scheduled = db.execute(
        select(schedule.c.course_id, course.c.code, course.c.name)
        .select_from(schedule.join(course, course.c.id == schedule.c.course_id))
        .where(scheduled_filter).distinct().order_by(course.c.code)
    ).all()

    # Missing evaluations count as pending, not as ineligible.
    pairs = db.execute(
        select(enrollment.c.student_id, schedule.c.course_id,
               func.coalesce(eligibility.c.status, "PENDING").label("status"))
        .select_from(schedule.join(enrollment, and_(
            enrollment.c.course_id == schedule.c.course_id,
            enrollment.c.academic_term_id == examination.academic_term_id,
            enrollment.c.status == "ENROLLED",
        )).join(student, student.c.id == enrollment.c.student_id)
          .outerjoin(eligibility, and_(
              eligibility.c.schedule_id == schedule.c.id,
              eligibility.c.student_id == enrollment.c.student_id,
          )))
        .where(scheduled_filter, student.c.is_active.is_(True))
    ).all()
    per_course = defaultdict(Counter)
    per_student = defaultdict(Counter)
    eligibility_totals = Counter()
    for student_id, course_id, status in pairs:
        normalized = status if status in {"ELIGIBLE", "INELIGIBLE"} else "PENDING"
        per_course[course_id][normalized] += 1
        per_student[student_id][normalized] += 1
        eligibility_totals[normalized] += 1

    student_categories = Counter()
    for statuses in per_student.values():
        if statuses["PENDING"]:
            student_categories["PENDING"] += 1
        elif statuses["ELIGIBLE"] and statuses["INELIGIBLE"]:
            student_categories["PARTIALLY_ELIGIBLE"] += 1
        elif statuses["ELIGIBLE"]:
            student_categories["FULLY_ELIGIBLE"] += 1
        else:
            student_categories["INELIGIBLE"] += 1

    course_rows = [{
        "course_id": row.course_id, "code": row.code, "name": row.name,
        "expected": sum(per_course[row.course_id].values()),
        "eligible": per_course[row.course_id]["ELIGIBLE"],
        "ineligible": per_course[row.course_id]["INELIGIBLE"],
        "pending": per_course[row.course_id]["PENDING"],
    } for row in scheduled]

    tickets = t("hall_tickets")
    ticket_counts = dict(db.execute(
        select(tickets.c.status, func.count()).where(tickets.c.examination_id == exam_id)
        .group_by(tickets.c.status)
    ).all())

    component = t("assessment_components")
    submission = t("marks_submissions")
    # Use the mapped component foreign key so this remains compatible with
    # either component_id or assessment_component_id naming.
    component_fk = next(
        column for column in submission.c
        if any(fk.target_fullname == "assessment_components.id" for fk in column.foreign_keys)
    )
    component_ids = select(component.c.id).where(component.c.examination_id == exam_id)
    submission_counts = dict(db.execute(
        select(submission.c.status, func.count())
        .where(component_fk.in_(component_ids)).group_by(submission.c.status)
    ).all())
    components = count(db, "assessment_components", component.c.examination_id == exam_id)
    components_with_submissions = int(db.scalar(
        select(func.count(func.distinct(component_fk)))
        .where(component_fk.in_(component_ids))
    ) or 0)

    result = t("student_results")
    result_course = t("course_results")
    result_statuses = dict(db.execute(
        select(result.c.status, func.count()).where(result.c.examination_id == exam_id)
        .group_by(result.c.status)
    ).all())
    published_filter = and_(result.c.examination_id == exam_id, result.c.status == "PUBLISHED")
    outcomes = dict(db.execute(
        select(result.c.outcome, func.count()).where(published_filter).group_by(result.c.outcome)
    ).all())
    published = sum(outcomes.values())
    mean = db.scalar(select(func.avg(result.c.sgpa)).where(published_filter))
    mean_sgpa = (float(Decimal(mean).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
                 if mean is not None else None)
    grades = db.execute(
        select(result_course.c.letter_grade, func.count())
        .select_from(result_course.join(result, result.c.id == result_course.c.student_result_id))
        .where(published_filter).group_by(result_course.c.letter_grade)
        .order_by(result_course.c.letter_grade)
    ).all()
    # Grade distribution counts course-result rows, not students.
    return {
        "examination": {"id": exam_id, "code": examination.code, "name": examination.name,
                        "status": examination.status, "academic_term_id": examination.academic_term_id},
        "summary": {"scheduled_courses": len(scheduled), "students_with_schedules": len(per_student),
                    "expected_eligibility_evaluations": len(pairs),
                    "issued_hall_tickets": ticket_counts.get("ISSUED", 0),
                    "published_results": published},
        "eligibility": {
            "eligible": eligibility_totals["ELIGIBLE"], "ineligible": eligibility_totals["INELIGIBLE"],
            "pending": eligibility_totals["PENDING"],
            "students": {key: student_categories[key] for key in
                         ("FULLY_ELIGIBLE", "PARTIALLY_ELIGIBLE", "INELIGIBLE", "PENDING")},
            "courses": course_rows,
        },
        "hall_tickets": {"ISSUED": ticket_counts.get("ISSUED", 0), "REVOKED": ticket_counts.get("REVOKED", 0)},
        "assessment": {
            "components": components, "components_without_submission": components - components_with_submissions,
            "submissions": {**{key: 0 for key in ("DRAFT", "SUBMITTED", "APPROVED", "RETURNED")}, **submission_counts},
        },
        "results": {
            "statuses": {**{key: 0 for key in ("DRAFT", "UNDER_REVIEW", "APPROVED", "RETURNED", "PUBLISHED")}, **result_statuses},
            "published_outcomes": {**{"PASS": 0, "FAIL": 0}, **outcomes},
            "pass_percentage": percentage(outcomes.get("PASS", 0), published),
            "average_sgpa": mean_sgpa,
            "grade_distribution": [{"grade": grade, "count": total} for grade, total in grades],
        },
    }


def academic_report(db):
    resources = ("departments", "programmes", "academic_terms", "courses", "students", "faculty",
                 "faculty_assignments")
    totals = {name: {"total": count(db, name), "active": count(db, name, t(name).c.is_active.is_(True))}
              for name in resources}
    enrollment = t("course_enrollments")
    totals["course_enrollments"] = {"total": count(db, "course_enrollments"),
                                   "active": count(db, "course_enrollments", enrollment.c.status == "ENROLLED")}
    programme = t("programmes")
    students = t("students")
    courses = t("courses")
    active_students = dict(db.execute(
        select(students.c.programme_id, func.count()).where(students.c.is_active.is_(True))
        .group_by(students.c.programme_id)
    ).all())
    active_courses = dict(db.execute(
        select(courses.c.programme_id, func.count()).where(courses.c.is_active.is_(True))
        .group_by(courses.c.programme_id)
    ).all())
    return {
        "totals": totals,
        "programmes": [{
            "id": row.id, "code": row.code, "name": row.name, "is_active": row.is_active,
            "students": active_students.get(row.id, 0), "courses": active_courses.get(row.id, 0),
        } for row in db.execute(select(programme.c.id, programme.c.code, programme.c.name,
                                       programme.c.is_active).order_by(programme.c.code))],
    }


def audit_history(db, *, page, page_size, q=None, action=None, entity_type=None, date_from=None, date_to=None):
    audit = t("audit_logs")
    user = t("users")
    relation = audit.outerjoin(user, user.c.id == audit.c.user_id)
    conditions = []
    if q and q.strip():
        needle = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        conditions.append(or_(
            audit.c.action.ilike(needle, escape="\\"),
            audit.c.entity_type.ilike(needle, escape="\\"),
            user.c.full_name.ilike(needle, escape="\\"),
            cast(audit.c.entity_id, String).ilike(needle, escape="\\"),
        ))
    if action:
        conditions.append(audit.c.action == action)
    if entity_type:
        conditions.append(audit.c.entity_type == entity_type)
    if date_from:
        conditions.append(audit.c.created_at >= datetime.combine(date_from, time.min, timezone.utc))
    if date_to:
        conditions.append(audit.c.created_at <= datetime.combine(date_to, time.max, timezone.utc))
    total = int(db.scalar(select(func.count()).select_from(relation).where(*conditions)) or 0)
    rows = db.execute(
        select(audit.c.id, audit.c.user_id, user.c.full_name.label("actor"),
               audit.c.action, audit.c.entity_type, audit.c.entity_id, audit.c.created_at)
        .select_from(relation).where(*conditions)
        .order_by(audit.c.created_at.desc(), audit.c.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).mappings().all()
    # Never expose raw details (which can contain free-form or sensitive data).
    return {
        "items": [dict(row) for row in rows], "total": total, "page": page, "page_size": page_size,
        "actions": list(db.scalars(select(audit.c.action).distinct().order_by(audit.c.action))),
        "entity_types": list(db.scalars(select(audit.c.entity_type).where(audit.c.entity_type.is_not(None)).distinct().order_by(audit.c.entity_type))),
    }


def csv_bytes(rows):
    """Excel-compatible UTF-8 CSV with formula injection protection."""
    def safe(value):
        if value is None:
            return ""
        if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
            return "'" + value
        return value
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Section", "Item", "Metric", "Value"])
    for row in rows:
        writer.writerow([safe(value) for value in row])
    return stream.getvalue().encode("utf-8-sig")


def exam_csv(report):
    exam = report["examination"]
    rows = [("Examination", exam["code"], key, value) for key, value in exam.items()]
    rows += [("Summary", exam["code"], key, value) for key, value in report["summary"].items()]
    rows += [("Eligibility evaluations", exam["code"], key, report["eligibility"][key])
             for key in ("eligible", "ineligible", "pending")]
    rows += [("Student eligibility", exam["code"], key, value) for key, value in report["eligibility"]["students"].items()]
    for course in report["eligibility"]["courses"]:
        rows += [("Course eligibility", f'{course["code"]} - {course["name"]}', key, course[key])
                 for key in ("expected", "eligible", "ineligible", "pending")]
    rows += [("Hall tickets", exam["code"], key, value) for key, value in report["hall_tickets"].items()]
    rows += [("Assessment", exam["code"], key, report["assessment"][key])
             for key in ("components", "components_without_submission")]
    rows += [("Marks submissions", exam["code"], key, value) for key, value in report["assessment"]["submissions"].items()]
    rows += [("Result workflow", exam["code"], key, value) for key, value in report["results"]["statuses"].items()]
    rows += [("Published outcomes", exam["code"], key, value) for key, value in report["results"]["published_outcomes"].items()]
    rows += [("Published analytics", exam["code"], key, report["results"][key])
             for key in ("pass_percentage", "average_sgpa")]
    rows += [("Grade distribution (course results)", item["grade"], "count", item["count"])
             for item in report["results"]["grade_distribution"]]
    return csv_bytes(rows)


def academic_csv(report):
    rows = [("Academic totals", name, metric, value) for name, counts in report["totals"].items()
            for metric, value in counts.items()]
    for programme in report["programmes"]:
        rows += [("Programme", f'{programme["code"]} - {programme["name"]}', metric, programme[metric])
                 for metric in ("is_active", "students", "courses")]
    return csv_bytes(rows)
