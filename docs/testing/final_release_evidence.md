# Final testing evidence

Historical pytest logs are listed below by filename. They are evidence of
earlier runs, not certification of the current checkout.

| Historical evidence file | Recorded pytest summary |
|---|---|
| [docs/testing/administrative_controls_tests.txt](administrative_controls_tests.txt) | 211 passed, 1 warning |
| [docs/testing/assessment_service_tests.txt](assessment_service_tests.txt) | 150 passed, 1 warning |
| [docs/testing/authentication_api_tests.txt](authentication_api_tests.txt) | 64 passed, 1 warning |
| [docs/testing/eligibility_service_tests.txt](eligibility_service_tests.txt) | 117 passed, 1 warning |
| [docs/testing/examination_service_tests.txt](examination_service_tests.txt) | 87 passed, 1 warning |
| [docs/testing/grading_result_service_tests.txt](grading_result_service_tests.txt) | 202 passed, 1 warning |
| [docs/testing/security_unit_tests.txt](security_unit_tests.txt) | 22 passed |
| [docs/testing/stage13_reports_tests.txt](stage13_reports_tests.txt) | 236 passed, 1 warning |

Previously supplied console evidence included 211 passing tests
at the administrative-controls checkpoint. Do not add this number to
later regression totals. Stage 13/14 and Docker results require actual verification.

## Current source verification

Source fingerprint (SHA-256): `ab53db7c87a38540ab4c218771bbdf696d21215d30d2c880ebd7687b83877559`

Executed locally: 2027-01-01T18:12:09+05:30

| Check | Result |
|---|---|
| Backend pytest | PASS |
| Frontend production build | PASS |
| Frontend lint | FAIL (exit 1) |

JUnit case totals (including parametrized cases): 236 passed, 0 failed, 0 error, 0 skipped.
Per-function outcome counts: [final_release_test_cases.csv](final_release_test_cases.csv).

## Manual checks

Use the final acceptance checklist and release checklist for role-based
workflows and PDF preview/download. Docker runtime and persistence must
be verified independently if using Docker. Automated tests and build success
are not equivalent to institutional acceptance.

## Frontend lint follow-up

See [Stage 16.1 verification](frontend_lint_fix_verification.md) for subsequent frontend checks. The original run above is preserved.
