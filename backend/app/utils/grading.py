def calculate_weighted_percentage(components):
    total = 0

    for component in components:
        total += (
            component["marks_obtained"]
            / component["maximum_marks"]
        ) * component["weightage"]

    return round(total, 2)


def calculate_sgpa(course_results):
    total_credits = 0
    weighted_points = 0

    for course in course_results:
        total_credits += course["credits"]
        weighted_points += (
            course["credits"] * course["grade_point"]
        )

    return round(weighted_points / total_credits, 2)


def determine_result(course_results):
    for course in course_results:
        if course["outcome"] != "PASS":
            return "FAIL"

    return "PASS"