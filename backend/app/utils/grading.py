from decimal import Decimal, ROUND_HALF_UP
from typing import Any


ZERO = Decimal("0")
HUNDRED = Decimal("100")
PRECISION = Decimal("0.01")


def to_decimal(value: Any) -> Decimal:
    """Convert a numeric value into a finite Decimal."""

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Numeric value must be finite.")

    return result


def round_value(value: Decimal) -> Decimal:
    """Round a value to two decimal places."""

    return value.quantize(
        PRECISION,
        rounding=ROUND_HALF_UP,
    )


def calculate_weighted_percentage(
    components: list[dict],
) -> Decimal:
    """Calculate the weighted percentage of assessment marks."""

    if not components:
        raise ValueError("Assessment components are required.")

    total = ZERO
    total_weightage = ZERO

    for component in components:

        obtained = to_decimal(component["marks_obtained"])
        maximum = to_decimal(component["maximum_marks"])
        weightage = to_decimal(component["weightage"])

        if maximum <= ZERO:
            raise ValueError("Maximum marks must be positive.")

        if not ZERO <= obtained <= maximum:
            raise ValueError("Obtained marks are out of range.")

        if not ZERO < weightage <= HUNDRED:
            raise ValueError("Invalid component weightage.")

        total += obtained / maximum * weightage
        total_weightage += weightage

    if total_weightage != HUNDRED:
        raise ValueError("Total weightage must equal 100%.")

    return round_value(total)


def calculate_sgpa(
    course_results: list[dict],
) -> Decimal:
    """Calculate credit-weighted semester grade point average."""

    if not course_results:
        raise ValueError("Course results are required.")

    total_credits = ZERO
    weighted_points = ZERO

    for course in course_results:

        credits = to_decimal(course["credits"])
        grade_point = to_decimal(course["grade_point"])

        if credits <= ZERO:
            raise ValueError("Course credits must be positive.")

        if grade_point < ZERO:
            raise ValueError("Grade points cannot be negative.")

        total_credits += credits
        weighted_points += credits * grade_point

    return round_value(
        weighted_points / total_credits
    )


def determine_result(
    course_results: list[dict],
) -> str:
    """Determine the overall examination outcome."""

    if not course_results:
        raise ValueError("Course results are required.")

    outcomes = [
        course["outcome"]
        for course in course_results
    ]

    if any(
        outcome not in {"PASS", "FAIL", "ABSENT"}
        for outcome in outcomes
    ):
        raise ValueError("Invalid course outcome.")

    return (
        "PASS"
        if all(outcome == "PASS" for outcome in outcomes)
        else "FAIL"
    )