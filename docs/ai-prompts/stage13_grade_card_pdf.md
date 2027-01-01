# Stage 13 enhancement — Direct grade-card PDF download

## Input to AI
Add a direct downloadable PDF button to the existing grade card, matching the hall ticket upgrade, without changing the working grade-card print preview or allowing access to provisional/draft results.

## Implementation
- Reuses the existing result-detail authorization and ownership checks.
- Adds GET /api/v1/results/{result_id}/pdf for published results only; revoked/draft/unpublished results are not downloadable.
- Uses saved course grades, percentages, credits, SGPA and outcome, without recalculating values.
- Reuses the Stage 13 authenticated frontend file download helper.
- Preserves the original Print Grade Card button and its styling.
- Uses ReportLab with multi-page course table support and standard Helvetica fonts. Browser printing remains an alternative for scripts not supported by those fonts.
- No database migration or new dependencies.
- Adds six regression tests.
