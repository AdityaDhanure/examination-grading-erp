# Stage 13 — Hall ticket printing, management reports and audit logs

## Input to AI
Inspect the actual React hall-ticket and grade-card source. Keep the working grade-card print code unchanged, repair the white hall-ticket print preview, provide direct hall-ticket PDF downloads, and add role-protected examination and academic reports, CSV export, and searchable audit activity.

## Implementation
- Hall ticket printing opens a standalone document with its own print stylesheet. The existing grade-card print implementation is unchanged.
- ReportLab generates a genuine downloadable PDF from the authoritative hall-ticket detail endpoint. It reuses existing role and student-ownership guards, rejects revoked tickets, and prevents browser caching. PDF uses standard Helvetica fonts; browser printing remains available for non-Latin names requiring system fonts.
- Reports and Analytics is available to Admin and Exam Cell; Audit Logs is Admin-only. Permissions are enforced in both React routes and FastAPI.
- Reports use database aggregates/read-only queries. Eligibility counts are current active enrolled students and non-cancelled course schedules; missing evaluations are pending. Student categories are mutually exclusive: pending first, otherwise fully/partially eligible or ineligible.
- Pass percentage is PASS / all published student results; mean SGPA uses non-null published SGPA values. Grade distribution counts published course-result rows. Draft/approved but unpublished results appear only in workflow counts.
- Academic summary counts master records and active records, plus programme-wise active students and courses. CSV exports aggregate data with spreadsheet formula protection.
- Audit history uses server-side search, filters and pagination; raw audit details are deliberately excluded to avoid revealing sensitive content. Date filters use UTC and displayed timestamps use the browser's local time.
- No schema migration and no additional dependency: existing ReportLab is used.

## Verification
1. Run `python -m pytest tests -q` in backend and save the report.
2. Run `npm.cmd run build` and `npm.cmd run lint`.
3. Verify hall-ticket direct PDF and isolated Print / Save PDF as a student and as an authorized manager. Check that revoked tickets cannot be downloaded.
4. Verify reports on an existing published ESE and an unpublished exam; export both CSV reports.
5. Verify audit filtering as Admin, and that the Audit Logs menu/API is blocked for other roles.
