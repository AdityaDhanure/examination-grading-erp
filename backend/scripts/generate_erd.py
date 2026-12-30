from pathlib import Path

import app.models
from app.database.base import Base


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "docs" / "diagrams"

OUTPUT_FILE = OUTPUT_DIR / "database_erd.puml"


DOMAIN_GROUPS = {
    "Authentication and Authorization": [
        "roles",
        "users",
        "audit_logs",
    ],
    "Academic Master Data": [
        "departments",
        "programmes",
        "academic_terms",
        "students",
        "faculty",
        "courses",
        "course_enrollments",
        "faculty_assignments",
    ],
    "Examination Planning": [
        "examinations",
        "examination_rooms",
        "examination_schedules",
    ],
    "Eligibility and Hall Tickets": [
        "eligibility_rules",
        "student_eligibility",
        "hall_tickets",
        "hall_ticket_items",
    ],
    "Assessment and Marks": [
        "assessment_components",
        "student_marks",
        "marks_submissions",
    ],
    "Grading and Results": [
        "grading_schemes",
        "grade_bands",
        "student_results",
        "course_results",
    ],
}


def generate_erd():

    tables = Base.metadata.tables

    lines = [
        "@startuml",
        "title Examinations and Grading ERP - Database ER Diagram",
        "",
        "hide circle",
        "skinparam linetype ortho",
        "skinparam shadowing false",
        "skinparam roundcorner 8",
        "skinparam defaultFontSize 12",
        "skinparam packageStyle rectangle",
        "skinparam ArrowColor #64748B",
        "skinparam entityBackgroundColor #F8FAFC",
        "skinparam entityBorderColor #334155",
        "skinparam packageBackgroundColor #EFF6FF",
        "skinparam packageBorderColor #64748B",
        "",
    ]

    for domain, table_names in DOMAIN_GROUPS.items():

        lines.append(f'package "{domain}" {{')

        for table_name in table_names:

            table = tables[table_name]

            lines.append(
                f'  entity "{table_name}" as {table_name} {{'
            )

            for column in table.columns:

                tags = []

                if column.primary_key:
                    tags.append("PK")

                if column.foreign_keys:
                    tags.append("FK")

                if not column.nullable:
                    tags.append("NOT NULL")

                suffix = (
                    f" <<{', '.join(tags)}>>"
                    if tags else ""
                )

                marker = "*" if not column.nullable else " "

                lines.append(
                    f"    {marker} {column.name} : "
                    f"{column.type}{suffix}"
                )

            lines.append("  }")
            lines.append("")

        lines.append("}")
        lines.append("")

    relationship_count = 0

    for table in Base.metadata.sorted_tables:

        for foreign_key in sorted(
            table.foreign_keys,
            key=lambda fk: (
                fk.column.table.name,
                fk.parent.name,
            ),
        ):

            parent = foreign_key.column.table.name
            child = table.name
            column = foreign_key.parent

            parent_cardinality = (
                "|o" if column.nullable else "||"
            )

            child_cardinality = (
                "o|" if column.unique
                or column.primary_key else "o{"
            )

            lines.append(
                f"{parent} {parent_cardinality}"
                f"--{child_cardinality} {child}"
                f" : {column.name}"
            )

            relationship_count += 1

    lines.extend(["", "@enduml"])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    OUTPUT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print("PlantUML ER diagram generated successfully")
    print(f"Total entities: {len(tables)}")
    print(f"Foreign key relationships: {relationship_count}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_erd()