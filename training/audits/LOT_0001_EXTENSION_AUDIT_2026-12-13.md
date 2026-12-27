# LOT-0001 partial candidate audit — 2026-12-13

## Scope
Six new synthetic defensive candidate records: CMCS-LOT0001-CAND-0099 through CMCS-LOT0001-CAND-0104.

## Checks performed during authoring
- Six records serialized as JSONL objects.
- Six unique IDs within this file.
- Required fields from the canonical plan populated.
- Each conversation contains one user message followed by one assistant message.
- Scenarios and provenance are non-empty; source_type is original_synthetic and split is train_candidate.
- Topics cover SMS privacy/correlation, merchant QR lifecycle, KYC retention and legal holds, HSM recovery governance, DNS dependency resilience, and agent-terminal patch attestation.
- All evidence and organizations are synthetic.

## Not performed / limitations
No repository validator or CI was executed. No exhaustive comparison against all branches, PRs, historical consolidated datasets, or embeddings was completed. No specialized secret/PII scanner or independent technical review was run. Therefore semantic uniqueness and technical correctness are not certified.

## Decision
Partial candidate extension only. This is not a 1,000-example lot. Official accepted counter remains unchanged at 0.
