# Requirements traceability — implementation assessment

Source: SE Tutorial 3, *AI-Assisted Requirements Engineering: Examinations
and Grading*, functional requirements and use-case catalogue (chapter 4),
BDD acceptance criteria (chapter 6), RTM (chapter 7), and its companion
RTM.csv (24 candidate requirement chains). The requirements are paraphrased;
their original identifiers and design links are preserved in implementation_rtm.csv.

- Each FR, story, AC and designed TC has a corresponding row, linked back to its
  stakeholder requirement and use case.
- **Implemented in demo** means the identified core workflow exists in the
  academic demonstration design, not that the entire institutional policy is
  validated.
- **Partial** means part of the original requirement is implemented, with the
  remaining scope noted.
- **Not implemented** means no corresponding workflow has been established.
- Named test functions are representative implementation tests. Existence in
  source is not proof of execution or complete acceptance; a passing subset
  does not establish full compliance with the original FR.
- Execution status is based on this script's optional final pytest JUnit
  report, never inferred from the total number of passing historical tests.
- All original stakeholder requirements remain candidates pending formal
  stakeholder validation. The demo uses four roles (ADMIN, EXAM_CELL, FACULTY,
  STUDENT) rather than separate Controller, HOD and other institutional roles.

## Implementation scope summary

- Implemented in demo: 14/24 requirements.
- Partial: 6/24 requirements.
- Not implemented: 4/24 requirements.

All 24 design chains are structurally present (12 stakeholder requirements); this is not 100% implementation or acceptance coverage.
