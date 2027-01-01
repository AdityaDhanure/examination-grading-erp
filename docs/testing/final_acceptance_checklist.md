# Final acceptance and integration checklist

Run this checklist on the existing development database. Use demonstration accounts and non-destructive actions; do not reset the database. Record actual results and evidence after execution, not before.

## Automated verification

| ID | Check | Expected | Actual / evidence |
|---|---|---|---|
| AUTO-01 | Backend pytest tests -q | 236 tests if all Stage 13 additions installed and baseline unchanged | Pending |
| AUTO-02 | npm run build | Successful production compilation | Pending |
| AUTO-03 | npm run lint | Successful lint check | Pending |
| AUTO-04 | API health endpoints | Both application and PostgreSQL connectivity healthy | Pending |

## Manual role-based acceptance

| ID | Role | Scenario | Expected | Actual / evidence |
|---|---|---|---|---|
| UAT-01 | Admin | Login and review academic records | Admin dashboard and authorized controls visible | Pending |
| UAT-02 | Admin | Create/edit a safe demonstration master record | Validation and audit entry | Pending |
| UAT-03 | Admin | Reset a non-admin demonstration password | Previous token rejected; login using new password works | Pending |
| UAT-04 | Exam Cell | View corrected published examination timetable | All intended courses scheduled; no timetable conflicts | Pending |
| UAT-05 | Exam Cell | View eligibility and hall tickets | Expected eligibility decisions and issued tickets | Pending |
| UAT-06 | Faculty | Open Assigned Courses | Only own assignments displayed | Pending |
| UAT-07 | Faculty | Open Assessment, enter/save/submit sample marks | Assigned components only; appropriate workflow status | Pending |
| UAT-08 | Faculty | Open My Submissions | Own submissions, review status and available remarks | Pending |
| UAT-09 | Exam Cell | Review and approve submitted marks for a new demonstration examination | Correct status and audit events | Pending |
| UAT-10 | Exam Cell | Calculate, submit, approve and publish new demonstration results | Grade and SGPA validation; published result available | Pending |
| UAT-11 | Student | Open My Timetable | Only own published enrolled courses and room/date/time | Pending |
| UAT-12 | Student | View own hall ticket; print and direct PDF download | Nonblank readable document, issued status | Pending |
| UAT-13 | Student | View own published grade card; print and direct PDF download | Saved grades, credits and SGPA match | Pending |
| UAT-14 | Student | Attempt access to other student's results or manager reports | Denied | Pending |
| UAT-15 | Admin / Exam Cell | Reports and Analytics, select published ESE | Published results only in analytics; CSV exports open | Pending |
| UAT-16 | Admin | Filter audit history | Expected actions, actors and timestamps | Pending |
| UAT-17 | Exam Cell / Faculty / Student | Navigate directly to audit logs | Access denied | Pending |
| UAT-18 | All four roles | Sign out and sign back in | Correct menus; route access enforced | Pending |

Avoid re-running mutation/approval flows on the already-published demonstration ESE result; verify the existing document read-only instead, or use a fresh demonstration examination for a full write-path test.

## Evidence to retain
- pytest output; production build and lint output.
- Representative screenshots of all four role dashboards, timetable, faculty submissions, hall ticket, grade card, reports and audit history.
- Example demonstration-only PDF and CSV files, with personal information removed where applicable.
- Git commit ID and date of verification.

Do not include passwords, access tokens, database credentials or unredacted sensitive personal details.
