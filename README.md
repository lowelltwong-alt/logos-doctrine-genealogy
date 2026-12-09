---
object_type: repository_readme
trust_zone: active_scaffold
lifecycle_status: active
provenance_note: "Created 2026-07-06 by Codex after owner acceptance of logos-governance-architecture Issue #83 for scaffold-only repo creation."
reason_for_inclusion: "State the repo role, authority boundary, non-authorizations, and validation commands before any doctrine-lineage data exists."
---

# Logos Doctrine Genealogy

`logos-doctrine-genealogy` is the doctrine lineage and profile-comparison plane
for the Logos project family.

Current status: scaffold-only, data-free.

Authority level: `interpretive_historical_profile_scoped`.

This repo may later hold governed doctrine-lineage, tradition/profile scoped
claims, theologian-to-theologian development records, and human judgment gates.
It is not ready for those records yet. The initial scaffold establishes front
doors, mirrors, source-trust rules, profile-scope rules, relationship-verb
controls, and fail-closed validators before data can exist.

## At a Glance

| | |
|---|---|
| **Role** | Lineage plane of the [Logos project family](https://github.com/lowelltwong-alt/logos-governance-architecture): how doctrines develop across theologians and traditions, kept separate from Scripture data and from source texts. |
| **Status** | Scaffold-only and data-free by design. The gates were built before any record may exist. |
| **What is built** | Five versioned JSON Schemas (doctrine node, genealogy edge, evidence packet, provenance, date block), source-trust tiers, profile-scope rules, mirrors of upstream governance values with freshness checks, and twelve fail-closed validators with a test suite, all run in CI. |
| **Design idea** | A contested doctrine stays scoped to the tradition or profile that holds it. Nothing here can promote itself, and AI output, embeddings and graph rank are never treated as theology. |
| **Upstream** | [`logos-governance-architecture`](https://github.com/lowelltwong-alt/logos-governance-architecture) owns authority and vocabulary; source intake lives in [`logos-boundary-literature`](https://github.com/lowelltwong-alt/logos-boundary-literature). |

Run every check with two commands (any OS):

```bash
python -m pip install pytest pyyaml
python scripts/run_validation_suite.py && python -m pytest -q
```

## Studies

[`studies/`](studies/README.md) holds provisional silver-sandbox research studies.
The Westminster study of Scripture and interpretation moved here on 2026-12-09 from
the former `logos-theology-anthropology-sandbox` repository, which is archived.

## Non-Authorizations

This scaffold does not authorize:

- doctrine-lineage records;
- source imports or source rows;
- reviewed-lineage promotion;
- graph truth, retrieval truth, or vector truth;
- Scripture text or chunk output;
- new relationship verbs, profiles, enum values, authority rungs, or evidence
  utility flags;
- theology authority.

## Required Entry Points

Read these before editing:

- [AGENTS.md](AGENTS.md)
- [AI_FRONT_DOOR.md](AI_FRONT_DOOR.md)
- [AI_TABLE_OF_CONTENTS.md](AI_TABLE_OF_CONTENTS.md)
- [governance/UPSTREAM_GOVERNANCE_CONTRACT.md](governance/UPSTREAM_GOVERNANCE_CONTRACT.md)
- [governance/AUTHORITY_AND_NON_AUTHORIZATION_RULES.md](governance/AUTHORITY_AND_NON_AUTHORIZATION_RULES.md)

## Validation

```powershell
python scripts\validate_governance_dependency_map_mirror.py
python scripts\validate_source_trust_rules.py
python scripts\validate_profile_scope_rules.py
python scripts\validate_theologian_lineage_relationship_rules.py
python scripts\validate_no_authority_leakage.py
python scripts\run_validation_suite.py
python -m pytest -q
git diff --check
```

The validators are intentionally conservative. If they block useful work, route
the decision back through `logos-governance-architecture` instead of weakening
this repo locally.

