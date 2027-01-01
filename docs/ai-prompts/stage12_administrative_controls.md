# Administrative controls

## Input to AI
Extend the existing FastAPI/PostgreSQL/React Examinations and Grading ERP to address the problems discovered during manual end-to-end testing: administrators could not reset other users' forgotten passwords, academic master data was read-only, and an incomplete MST timetable could not be corrected after publication. Preserve existing approved marks and published results, apply server-side role checks, validate all data, audit mutations, and avoid unnecessary database migrations and repeated verification work.

## Implemented design
- Admin-only creation and restricted editing of departments, programmes, academic terms, courses, student/faculty profiles, enrollments and faculty assignments. Foreign-key identities, historic credits and structural fields cannot be edited; no hard deletion.
- Admin-only password reset for non-admin accounts. Passwords are hashed using the existing Argon2id utility. JWTs issued by login are bound to the stored password hash through a keyed HMAC; old sessions are rejected after changing/resetting the password. Pre-upgrade tokens need a fresh login once. No plaintext password, raw hash or token is written to audit logs.
- ADMIN and EXAM_CELL can inspect the full-term schedule completeness and reopen incomplete published timetables when no hall tickets or results exist. Existing eligibility/assessment records remain intact; related schedules are locked from edit. The existing planning UI uses full-term publication checks.
- The original direct publish API keeps intentional partial-examination support for never-reopened exams (require_complete defaults to false); reopened exams always require completeness. In the current schema this means all courses with active enrolled students in the academic term. Program-specific/selected-course exam scopes can be a later enhancement.
- Session invalidation here addresses password changes/reset; account reactivation behavior is unchanged.
- Operational assumption: corrections occur while the exam workflow is not concurrently being processed by another officer. Existing scheduling advisory lock serializes schedule and academic mutations, but other workflow services do not share that lock.

## Verification to run
From backend, run the full existing pytest suite including test_administration_api.py, and from frontend run build and lint. Manually use Academic Data > Account Recovery, then Academic Data > Timetable Correction and verify the student timetable. Do not place passwords, tokens, or personal email addresses in test evidence.
