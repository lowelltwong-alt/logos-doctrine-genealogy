from __future__ import annotations

from pathlib import Path

try:
    from _validation import ROOT, data_files, fail, has_true_authorization, read_text
except ModuleNotFoundError:  # pragma: no cover - exercised by pytest package import
    from scripts._validation import ROOT, data_files, fail, has_true_authorization, read_text


DOCKET_PATH = "docs/roadmap/source-intake-docket.md"
PROVENANCE_SCHEMA = "schemas/doctrine_genealogy/doctrine_provenance.v1.schema.json"

REQUIRED_DOCKET_TOKENS = {
    "object_type: source_intake_docket",
    "trust_zone: active_scaffold",
    "Selected lane: `DR-OPTION-B`",
    "DR-OWNER-20261209-001",
    "issue #4",
    "data_free_until_later_authorization: true",
    "## 2. Licensing Posture",
    "## 3. Trust-Tier Handling",
    "## 4. Citation Shape",
    "## 5. Source-Row Validator Requirements",
    "## 6. Contamination Risks",
    "logos-boundary-literature",
    "SOURCE_INTAKE_REVIEW_WORKFLOW.md",
    "AUTHORITY_LADDER_CROSSWALK.md",
    "SIR-8",
    "This repo does not run a\nsecond intake",
    "This docket does not authorize:",
    "doctrine-lineage records",
    "source imports or source rows",
    "reviewed-lineage promotion",
    "graph/retrieval/vector truth",
    "Scripture or chunk output",
    "theology authority",
}

CITATION_FIELDS = ("ref", "ladder_rung", "citation_locator", "citation_mode")

FORBIDDEN_PROMOTION_TOKENS = {
    "source rows are authorized",
    "source imports are authorized",
    "quotation is authorized",
    "doctrine-lineage records are authorized",
    "theology authority is authorized",
}


def validate(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    path = root / DOCKET_PATH
    if not path.exists():
        return [f"missing {DOCKET_PATH}"]

    text = read_text(root, DOCKET_PATH)
    for token in sorted(REQUIRED_DOCKET_TOKENS):
        if token not in text:
            errors.append(f"source-intake docket missing required token: {token!r}")

    lowered = text.lower()
    for token in sorted(FORBIDDEN_PROMOTION_TOKENS):
        if token in lowered:
            errors.append(f"source-intake docket contains unauthorized promotion phrase: {token}")

    for field in has_true_authorization(text):
        errors.append(f"source-intake docket sets authority field true: {field}")

    schema = read_text(root, PROVENANCE_SCHEMA)
    for field in CITATION_FIELDS:
        if f"{field}:" not in text:
            errors.append(f"source-intake docket citation shape missing field: {field}")
        if f'"{field}"' not in schema:
            errors.append(f"citation field {field} not found in mirrored {PROVENANCE_SCHEMA}")

    unexpected = [p for p in data_files(root) if p.name not in {"README.md", ".gitkeep"}]
    for p in unexpected:
        errors.append(f"DR-OPTION-B lane must stay data-free; unexpected data file: {p.relative_to(root)}")

    return errors


def main() -> int:
    errors = validate()
    if not errors:
        print("Source-intake docket validation passed.")
    return fail(errors)


if __name__ == "__main__":
    raise SystemExit(main())
