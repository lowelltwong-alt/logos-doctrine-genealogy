# Task Handoff: T790

- task_id: T790 (unify the Logos repos into one cohesive project)
- agent: claude (claude-opus-5-5)
- repo scope here: fold the Westminster study from `logos-theology-anthropology-sandbox` into `studies/`
- owner decision: 2026-12-09, Ama chose "Five: fold sandbox into doctrine" (four Logos repos plus AIRCA as a sibling)
- status: complete_pending_merge

## What changed

- `studies/README.md` and `studies/westminster_scripture/README.md` (study plan, silver-sandbox label, provenance from sandbox commit `8812db3`).
- `studies/westminster_scripture/records.py`, `graph.py`: copied unchanged except the `src.` import path.
- `tests/test_westminster_records.py`, `tests/test_westminster_graph.py`: copied, import paths updated.
- Front door, table of contents and README point to `studies/`; `.gitignore` keeps study captures and raw files out.

## Not changed

No doctrine-lineage records, source rows, imports, validators or registry mirrors.

## Validation

- `python scripts/run_validation_suite.py`: passed (11 checks).
- `python -m pytest -q`: 59 passed.

## Next agent

After merge the sandbox repo gets a pointer README and is archived (owner-approved). The governance registry records the fold in the same T790 work.
