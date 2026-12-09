# Westminster study: Scripture and interpretation

One deep study of Westminster's account of Scripture and interpretation, connected
to studies of earlier alternatives and later reception.

**PUBLIC SILVER SANDBOX:** provisional, reversible, non-canonical, non-authoritative,
not gold or reviewed-gold, not church- or theologian-community-approved, not a
completed translation, correction-inviting and revocable.

Provenance: moved on 2026-12-09 (T790) from the standalone repository
`lowelltwong-alt/logos-theology-anthropology-sandbox` at commit `8812db3`, on the
owner's decision to fold that repo into `logos-doctrine-genealogy`. Code and tests
are unchanged apart from import paths (`src.` became `studies.westminster_scripture.`).
The earlier history stays readable in the archived repository.

## Current status

Setup only. No studies, research claims, source collections or software releases have
been accepted. Nothing here implies endorsement by any church, theologian,
denomination or related project.

The declared method treats Scripture as the primary normative source, examines
literary, linguistic, historical and canonical context, presents contrary evidence
and makes provisional judgments with explicit reasoning and limits. Westminster is
studied as one labeled tradition view, not as the family's default.

## Planned studies

- Scripture's interpretive authority: a Westminster-centered study.
- Earlier and contemporary alternatives: selected Belgic Confession, Thirty-nine
  Articles and Council of Trent materials.
- Later reception and confessional variation: selected Savoy, Second London Baptist
  and American Westminster materials.

Planned deliverables are readable studies, an offline evidence explorer, traceable
evidence and counterevidence, and a tested correction/dependency workflow. Sources,
editions, adoption events and interpretations remain distinct.

## Milestones

- M1: independently accepted first study and evidence viewer, with limitations.
- M2: all three connected studies and cross-study comparison.
- M3: corrected v0.1, final reviews, reproducible release and a future-work backlog.

Plans and passing engineering tests are not completed theology. Milestone credit
requires the actual evidence, review and deliverables.

## Code

- `records.py`: provisional source/claim/decision metadata interfaces with stable
  identities, content-bound revisions and declared rights bindings. Structural checks
  only; they authenticate no human or source and establish no theological truth.
- `graph.py`: revision dependency graph over those records.
- Tests: `tests/test_westminster_records.py`, `tests/test_westminster_graph.py`
  (synthetic data only).

Private captures and runtime state stay outside the repository (`.gitignore` covers
`private/`, `runtime/`, `captures/` and `raw/`).
