---
object_type: source_intake_docket
trust_zone: active_scaffold
lifecycle_status: proposed
provenance_note: "Drafted 2026-12-09 by Claude after the owner selected DR-OPTION-B (DR-OWNER-20261209-001, recorded in issue #4)."
reason_for_inclusion: "Set the licensing, trust-tier, citation, validator, and contamination conditions that any future doctrine-genealogy source reference must meet, before any source row exists."
---

# Source-Intake Docket (DR-OPTION-B)

Selected lane: `DR-OPTION-B`. Owner decision: `DR-OWNER-20261209-001`, recorded
in [issue #4](https://github.com/lowelltwong-alt/logos-doctrine-genealogy/issues/4).

This docket is non-importing. It does not add source rows, source text, or
doctrine-lineage records. It does not rank any source as doctrine authority.
`data_free_until_later_authorization: true` remains in force.

## 1. Where Sources Live

This repo does not own source identity.

| Source kind | Owner repo | How this repo refers to it |
|---|---|---|
| Canonical Scripture (S0) | `logos-scripture-graph` | Stable Scripture reference only |
| Patristic, commentary, theologian, conciliar, heterodox, and other boundary sources | `logos-boundary-literature` | Reviewed boundary source ID |
| Authority rungs, profiles, relationship verbs, controlled values | `logos-governance-architecture` | Mirrored value only |

Source intake review happens once, in `logos-boundary-literature`, under its
`governance/SOURCE_INTAKE_REVIEW_WORKFLOW.md`. This repo does not run a
second intake for the same source. A boundary source is usable here only after
its review record reaches SIR-8 sign-off by a named human reviewer.

## 2. Licensing Posture

- This repo stores no source text. That covers quotations too, until a later
  owner decision changes this.
- The licensing decision belongs to the boundary review record (SIR-3). This
  repo inherits that decision and never upgrades it.
- `restricted_do_not_ingest`, `citation_only`, `unknown_license`, and
  `requires_human_source_review` sources may be referenced by locator only, and
  only if the boundary record sets `citation_allowed: true`.
- A public-domain ancient work does not make a modern edition or translation
  public domain. The rights status belongs to the exact edition and translation.

## 3. Trust-Tier Handling

Two systems stay separate:

- The boundary **trust level** answers "how safely can this be used without
  contaminating Scripture?"
- The doctrine **authority rung** (S0 to S7, `registry/source_trust_tiers.yaml`)
  answers "how much authority may this carry in a scoped doctrine claim?"

Rules:

- Use `logos-boundary-literature/governance/AUTHORITY_LADDER_CROSSWALK.md` to
  assign a rung. Do not invent a mapping here.
- A rung is assigned per citation in `source_basis[].ladder_rung`, not per
  source forever.
- `quarantine_unreviewed` sources get no rung and cannot be cited.
- `disputed_attribution` is a warning state that needs attribution review
  before any rung is assigned.
- Retrieval usefulness, citation counts, embeddings, and AI confidence never
  raise a rung.
- S0 is assigned only to references resolved through `logos-scripture-graph`.
  S1 membership remains owner-reserved upstream.

## 4. Citation Shape

Future citations must fit the mirrored
`schemas/doctrine_genealogy/doctrine_provenance.v1.schema.json`
`source_basis_entry`, without local extension:

```yaml
ref: ""               # reviewed boundary source ID, or Scripture reference for S0
ladder_rung: ""       # S0..S7 from the mirrored authority_rung enum
citation_locator: ""  # edition-specific locator (book/chapter/section/page/line)
citation_mode: ""     # quotation | paraphrase | allusion | summary
```

- `citation_mode: quotation` stays blocked while source text is not allowed.
- `citation_locator` must name the edition reviewed in the boundary record.
- If a needed field does not exist in the mirrored schema, stop and route the
  change to `logos-governance-architecture`.

## 5. Source-Row Validator Requirements

Before any source reference is allowed in this repo, a future validator must
fail closed on each of these conditions:

1. `ref` does not resolve to a boundary review record with SIR-8 sign-off, or to
   a Scripture reference resolved by `logos-scripture-graph`.
2. That boundary record has `citation_allowed: false`.
3. `ladder_rung` is not in the mirrored `authority_rung` enum, or conflicts with
   the crosswalk row for the source's trust level.
4. The trust level is `quarantine_unreviewed`, or attribution is unreviewed
   while the trust level is `disputed_attribution`.
5. `citation_mode` is `quotation` while quotation is still blocked.
6. `citation_locator` is empty or names a different edition than the review.
7. Any source text, excerpt, or verse-length quoted string appears in the
   record.
8. `method` is `ai_staged` and `review_status` is `reviewed` without a named
   human reviewer.
9. A field or value is used that does not exist in the mirrored schemas.

This docket defines those checks. Building the validator is a later task,
because there are no rows to validate yet.

## 6. Contamination Risks

| Risk | Example | Control |
|---|---|---|
| Boundary text treated as Scripture | A patristic paraphrase cited as S0 | S0 only via `logos-scripture-graph` references |
| Reception treated as binding | A single Father's reading recorded as the doctrine | S4 is witness, never binding by itself; tradition scope required |
| Rights laundering | Quoting a modern translation of a public-domain work | Rights belong to the edition and translation (SIR-3) |
| Attribution drift | A pseudepigraphal work cited under the traditional author | Attribution review before any rung |
| Forgery or hoax | A modern fake gospel used as evidence | `known_forgery_or_fake` is S7 only, for identification and refutation |
| AI inference as evidence | An AI summary used as the source basis | `ai_staged` cannot be `reviewed` without a human reviewer |
| Double intake | The same source reviewed differently in two repos | Intake only in `logos-boundary-literature` |
| Scope collapse | A tradition-specific reading presented as universal | `tradition_scope` required; disputed scope preserved |

## Non-Authorization

This docket does not authorize:

- doctrine-lineage records;
- source imports or source rows;
- reviewed-lineage promotion;
- graph/retrieval/vector truth;
- Scripture or chunk output;
- new relationship verbs, profiles, enum values, authority rungs, or evidence
  utility flags;
- theology authority;
- Codex or Claude inference of doctrine, orthodoxy, source preference, or
  historical influence.

## Next Gate

The next step needs a separate owner decision. One candidate is a boundary
dry-run review of one low-risk source. Another is a different DR lane. Neither
is selected by this docket.
