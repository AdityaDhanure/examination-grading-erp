from sqlalchemy import inspect, text

import app.models
from app.database.base import Base
from app.database.session import engine


def verify_database_schema() -> bool:
    inspector = inspect(engine)

    expected_tables = set(Base.metadata.tables.keys())

    physical_tables = set(
        inspector.get_table_names(schema="public")
    )

    application_tables = physical_tables - {"alembic_version"}

    missing_tables = expected_tables - application_tables
    unexpected_tables = application_tables - expected_tables

    print("=" * 65)
    print("EXAMINATIONS AND GRADING ERP")
    print("DATABASE SCHEMA VERIFICATION")
    print("=" * 65)

    with engine.connect() as connection:
        database_info = connection.execute(
            text(
                "SELECT current_database(), "
                "current_user, current_schema()"
            )
        ).one()

        print(f"Database: {database_info[0]}")
        print(f"Database user: {database_info[1]}")
        print(f"Schema: {database_info[2]}")

    print("-" * 65)
    print(f"Expected application tables: {len(expected_tables)}")
    print(f"Actual application tables:   {len(application_tables)}")
    print(f"Total physical tables:       {len(physical_tables)}")
    print(f"Missing tables:              {len(missing_tables)}")
    print(f"Unexpected tables:           {len(unexpected_tables)}")
    print("-" * 65)

    expected_foreign_keys = sum(
        len(table.foreign_key_constraints)
        for table in Base.metadata.tables.values()
    )

    actual_foreign_keys = 0
    actual_primary_keys = 0

    for table_name in sorted(expected_tables):

        if table_name not in application_tables:
            print(f"[FAIL] {table_name}: Table missing")
            continue

        columns = inspector.get_columns(
            table_name,
            schema="public",
        )

        foreign_keys = inspector.get_foreign_keys(
            table_name,
            schema="public",
        )

        primary_key = inspector.get_pk_constraint(
            table_name,
            schema="public",
        )

        actual_foreign_keys += len(foreign_keys)

        if primary_key.get("constrained_columns"):
            actual_primary_keys += 1

        print(
            f"[FOUND] {table_name:<25} "
            f"Columns: {len(columns):<3} "
            f"Foreign keys: {len(foreign_keys)}"
        )

    print("-" * 65)

    print(f"Expected foreign keys: {expected_foreign_keys}")
    print(f"Actual foreign keys:   {actual_foreign_keys}")
    print(f"Primary keys:          {actual_primary_keys}")

    if missing_tables:
        print("Missing:", sorted(missing_tables))

    if unexpected_tables:
        print("Unexpected:", sorted(unexpected_tables))

    passed = (
        not missing_tables
        and not unexpected_tables
        and actual_foreign_keys == expected_foreign_keys
        and actual_primary_keys == len(expected_tables)
        and "alembic_version" in physical_tables
    )

    print("=" * 65)

    if passed:
        print("FINAL RESULT: DATABASE SCHEMA VERIFICATION PASSED")
    else:
        print("FINAL RESULT: DATABASE SCHEMA VERIFICATION FAILED")

    print("=" * 65)

    return passed


if __name__ == "__main__":
    raise SystemExit(
        0 if verify_database_schema() else 1
    )