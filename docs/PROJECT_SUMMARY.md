# Examinations and Grading ERP — Project summary

## Purpose
A role-based academic examination management module integrating academic master data, examination planning, eligibility, hall tickets, assessments, grading and result publication.

## Architecture
React/TypeScript frontend -> FastAPI REST API -> services and repositories -> SQLAlchemy ORM -> PostgreSQL. Alembic manages the relational schema. JWT authentication and Argon2id password hashing protect account access. ReportLab generates PDF documents; report APIs provide CSV output.

## Actors and functional scope

| Actor | Major responsibilities |
|---|---|
| Administrator | Manage users, password recovery, academic master records, reports and audit records |
| Examination Cell | Examination scheduling, eligibility rules and decisions, hall tickets, marks approval, grading schemes, result review and publishing |
| Faculty | Assigned courses, assessment components, marks entry, submission and review feedback |
| Student | Published timetable, own eligibility, issued hall ticket and published result/grade card |

The initial migrated database contains 25 application entities, 50 foreign-key relationships, 25 primary-key constraints, 29 unique constraints and 36 explicit check constraints. Alembic uses its own additional version table.

## Main examination workflow
1. Configure academic data and assign faculty/enroll students.
2. Plan and publish an examination with conflict and capacity checks.
3. Evaluate eligibility, then issue hall tickets for eligible courses.
4. Entry and submission of marks by assigned faculty.
5. Review and approve marks or return them for correction.
6. Configure grading bands and calculate weighted marks, credits and SGPA.
7. Review, approve and publish student results.
8. Student accesses own published grade card; administrators and examination cell view aggregate analytics.

## Security and data integrity
Authenticated APIs enforce roles and student ownership, with password hashing and password-change token invalidation. Database foreign keys and uniqueness/check constraints preserve integrity. Administrative corrections protect downstream records; issued hall tickets and published results have explicit restrictions.

## Testing evidence
The earlier confirmed backend regression run contained 211 passing tests. Stage 13 added 25 tests for reports, audit permissions, and PDF downloads; the expected combined count is 236 if all additions are present. Record the actual final pytest result and frontend build/lint result in the testing evidence folder. Do not claim expected counts as observed outcomes.

## Deployment
The optional Docker demonstration stack uses a separate PostgreSQL named volume, a single FastAPI backend, and an Nginx-hosted React build. Deployment is local and loopback-only by default; it is not a public, production-ready deployment.

## Known limitations
Current eligibility reporting uses active enrolled student-course pairs; analytics exclude draft results. Hall-ticket and grade-card files are demonstration documents, not official institutional documents. PDF generation uses standard fonts; browser printing is an alternative for unsupported scripts. The current exam model assumes full-term course scope for complete timetable publishing. Exact final acceptance, deployment status and screenshots depend on tests performed on the actual machine.
