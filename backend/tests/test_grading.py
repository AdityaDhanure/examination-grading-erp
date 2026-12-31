from decimal import Decimal

import pytest

from app.utils.grading import (
    calculate_weighted_percentage,
    calculate_sgpa,
    determine_result,
)


def test_weighted_percentage():

    components = [
        {
            "marks_obtained": 34,
            "maximum_marks": 40,
            "weightage": 40,
        },
        {
            "marks_obtained": 52,
            "maximum_marks": 60,
            "weightage": 60,
        },
    ]

    assert calculate_weighted_percentage(
        components
    ) == Decimal("86.00")


def test_different_maximum_marks():

    components = [
        {
            "marks_obtained": 25,
            "maximum_marks": 50,
            "weightage": 40,
        },
        {
            "marks_obtained": 80,
            "maximum_marks": 100,
            "weightage": 60,
        },
    ]

    assert calculate_weighted_percentage(
        components
    ) == Decimal("68.00")


@pytest.mark.parametrize(
    "marks,maximum,weightage",
    [
        (10, 0, 100),
        (-1, 100, 100),
        (101, 100, 100),
        (50, 100, 90),
        (50, 100, 110),
        (50, 100, 0),
    ],
)
def test_invalid_component(marks, maximum, weightage):

    with pytest.raises(ValueError):

        calculate_weighted_percentage([
            {
                "marks_obtained": marks,
                "maximum_marks": maximum,
                "weightage": weightage,
            }
        ])


def test_empty_components():

    with pytest.raises(ValueError):
        calculate_weighted_percentage([])


def test_sgpa():

    courses = [
        {"credits": 4, "grade_point": 9},
        {"credits": 3, "grade_point": 8},
    ]

    assert calculate_sgpa(
        courses
    ) == Decimal("8.57")


def test_sgpa_with_failed_course():

    courses = [
        {"credits": 4, "grade_point": 9},
        {"credits": 3, "grade_point": 0},
    ]

    assert calculate_sgpa(
        courses
    ) == Decimal("5.14")


@pytest.mark.parametrize(
    "credits,grade_point",
    [
        (0, 8),
        (-3, 8),
        (3, -1),
    ],
)
def test_invalid_sgpa_inputs(credits, grade_point):

    with pytest.raises(ValueError):

        calculate_sgpa([
            {
                "credits": credits,
                "grade_point": grade_point,
            }
        ])


def test_empty_sgpa():

    with pytest.raises(ValueError):
        calculate_sgpa([])


@pytest.mark.parametrize(
    "outcomes,expected",
    [
        (["PASS", "PASS"], "PASS"),
        (["PASS", "FAIL"], "FAIL"),
        (["PASS", "ABSENT"], "FAIL"),
        (["FAIL", "FAIL"], "FAIL"),
    ],
)
def test_result_outcome(outcomes, expected):

    courses = [
        {"outcome": outcome}
        for outcome in outcomes
    ]

    assert determine_result(courses) == expected


def test_empty_result():

    with pytest.raises(ValueError):
        determine_result([])


def test_invalid_result_outcome():

    with pytest.raises(ValueError):

        determine_result([
            {"outcome": "UNKNOWN"}
        ])


@pytest.mark.parametrize(
    "marks,expected",
    [
        (0, "0.00"),
        (100, "100.00"),
        (Decimal("79.995"), "80.00"),
    ],
)
def test_percentage_boundaries(marks, expected):

    assert calculate_weighted_percentage([
        {
            "marks_obtained": marks,
            "maximum_marks": 100,
            "weightage": 100,
        }
    ]) == Decimal(expected)