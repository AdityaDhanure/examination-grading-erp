# Assessment and Marks Management Service

## Objective

Implement the third priority functional service of
the Examinations and Grading ERP.

## Development Approach

AI-assisted coding with human implementation,
execution and functional verification.

## AI Prompt

Implement configurable assessment components,
faculty-specific course authorization, bulk marks
entry, marks validation, submission, approval,
return and resubmission.

Reuse the existing FastAPI, SQLAlchemy, PostgreSQL,
JWT authentication, RBAC and audit logging
architecture.

Generate automated integration tests using the
existing transaction isolation fixtures.

## Implemented Components

- Assessment request and response schemas
- Assessment repository
- Assessment business service
- Assessment API router
- Faculty course assignment verification
- Assessment component configuration
- Bulk student marks entry
- Marks submission and review workflow
- Audit logging
- Automated integration tests

## Business Rules

- Maximum marks must be positive.
- Passing marks cannot exceed maximum marks.
- Combined component weightage cannot exceed 100%.
- Faculty can enter marks only for assigned courses.
- Student enrollment is verified before marks entry.
- Obtained marks cannot exceed maximum marks.
- Absent students cannot have numeric marks.
- All student records must be completed before submission.
- Submitted and approved marks are locked.
- Returned marks can be corrected and resubmitted.
- Review operations require administrative authorization.

## Testing

- Existing automated tests: 117
- New assessment integration tests: 33
- Planned combined test count: 150

Actual test results and coverage: Pending execution.

## Design Decisions and Limitations

- Decimal arithmetic is used for marks and weightage.
- Bulk marks requests are validated before persistence.
- PostgreSQL advisory locks serialize assessment mutations.
- Each assessment component has one responsible faculty submission.
- Assessment configuration is locked after marks entry begins.
- Result calculation will require approved marks and
  total component weightage of exactly 100%.
- Eligibility and marks recording remain separate.
- Automatic grade calculation is implemented in the
  subsequent grading and result processing service.
- Review and approval authority is assigned to Admin
  and Exam Cell for this academic implementation.

## Verified Testing Results

- Total automated tests: 150
- Passed: 150
- Failed: 0
- New assessment tests passed: 33
- Existing regression tests passed: 117
- Pass percentage: 100%
- Overall statement coverage: 90%
- Executable statements: 1212
- Covered statements: 1094
- Uncovered statements: 118
- Assessment repository coverage: 100%
- Assessment router coverage: 100%
- Assessment service coverage: 88%
- Execution time: 66.66 seconds
- Dependency warnings: 1

All assessment and marks management tests passed.
No regression failures were detected.
