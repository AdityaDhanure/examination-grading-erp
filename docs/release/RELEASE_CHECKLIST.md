# Release checklist (v1.0.0-demo proposed)

Mark each item only after actual verification. This is a local academic
demonstration release, not an official production or institutional release.

- [ ] Original RTM gaps reviewed and explicitly accepted for demo scope.
- [ ] Current backend regression run successful.
- [ ] Current frontend production build and lint successful.
- [ ] Four roles sign in; faculty sees only authorized course/marks operations.
- [ ] Exam timetable, eligibility, hall ticket, marks approval and grade publication work end to end.
- [ ] Hall-ticket and grade-card PDFs open, contain expected data, and deny unauthorized access.
- [ ] Reports, CSV export, and admin-only audit records tested.
- [ ] If Docker is used, all three services healthy; data survives normal restart.
- [ ] README and traceability reviewed; screenshots contain only consented/demo data.
- [ ] Git staged changes checked for secrets, tokens, passwords, dumps and personal data.
- [ ] Git commit and optional annotated tag pushed successfully.

## Scope not established
Question-paper approval and student revaluation are not included in the verified
demo. Cross-term CGPA, formal moderation and digitally verifiable transcripts
are not established. Role adaptations and limited reporting scope are recorded
in the RTM. No institutional approval, production security audit, or public
hosting is claimed.

## Git
Review with git status and git diff. Commit the intended files once, then
push main. If the demo checks pass and documentation scope is accepted, use
an annotated tag v1.0.0-demo (or the next unused tag). Do not force-update an
existing tag. Never commit .env, .env.docker, DB backups, JWT material, real
credentials, or unredacted screenshots.
