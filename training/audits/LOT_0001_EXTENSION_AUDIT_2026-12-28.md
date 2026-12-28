# LOT-0001 — extension candidate audit (2026-12-28)

## Decision
Six synthetic defensive candidates are proposed. This is a partial extension, not a 1,000-example lot. The official accepted counter remains 0/700 lots and 0/700,000 examples.

## Repository baseline checked
- Default branch: `main`; repository is writable.
- Canonical register: `training/VALIDATED_BATCH_REGISTER.md` (blob SHA `3c17db479032041611c1f4599459b50afa433b15`), which declares LOT-0001 next and zero accepted lots.
- Canonical plan and allocation read from `plan/cybersecurity-corpus-700k-2026-11-26`; LOT-0001 is in the Mobile Money wallet workstream.
- Branch search for `corpus` completed: 25 results on first page, no next-page results.
- Open corpus PR inventory reviewed. Existing candidate branches and PRs remain unmerged; no evidence supports counting them as accepted.
- PR #95's inventory records 110 candidates through CAND-0134, with one structural defect in the historical inventory later corrected on the source branch. PR #79 confirms the correction commit `2603ddc979363579f89ea99fe4315d0fab450e1c`; candidates remain pending human review.

## New candidate records
- `CMCS-LOT0001-CAND-0135`: USSD dialogue-state recovery separated from financial transaction state during gateway failover.
- `CMCS-LOT0001-CAND-0136`: same webhook event ID with altered payload/tenant binding; quarantine rather than duplicate acknowledgement.
- `CMCS-LOT0001-CAND-0137`: callback sender SSRF risk from merchant-controlled URLs and DNS resolution changes.
- `CMCS-LOT0001-CAND-0138`: settlement cut-off mismatch across time zones and late correction accounting.
- `CMCS-LOT0001-CAND-0139`: recycled SIM number and account recovery identity assurance.
- `CMCS-LOT0001-CAND-0140`: agent offline float reconciliation across divergent terminal queues and paper evidence.

## Checks executed on the six new records
- JSONL parsing: 6/6.
- Required canonical fields: 6/6.
- IDs valid and unique within this file: 6/6.
- Enumerations: 6/6.
- Scenario minimum length: 6/6.
- Message order user → assistant: 6/6.
- Non-empty messages and per-message maximum length: 6/6.
- Prompt and answer minimum lengths: 6/6.
- Synthetic provenance and non-empty tags: 6/6.
- Exact duplicates within this file: 0.
- Structural rejects: 0.

## External technical basis consulted 2026-12-28
- OWASP Webhook Security Cheat Sheet: authenticated event identity, replay handling, durable idempotency, SSRF protections for callback senders, rate limits, and secret-safe logging.
- OWASP WSTG-APIT-09 Inbound Webhooks: duplicate and concurrent delivery testing, including event-ID reuse with changed payload.
- OWASP MASVS: mobile storage, cryptography, authentication, network and privacy control groups.
These sources inform the review criteria; they do not certify these six scenarios.

## Not performed
- No exhaustive content-hash or exact-conversation comparison against every historical file in main, every PR head and every commit reachable from all branches.
- No embedding-based nearest-neighbor comparison; semantic uniqueness remains unproven.
- No specialized DLP/secret scanner.
- No independent Mobile Money, telecom, accounting or cryptography expert review.
- No licensing review needed for the six original synthetic records, but provenance remains subject to human confirmation.
- No full repository CI result claimed.

## Counting
- New candidates in this PR: 6.
- Structurally valid at authoring: 6.
- Rejected: 0.
- Official examples credited: 0.
- Accepted lots: 0/700.
- Next accepted lot: LOT-0001.

No merge, no change to main, no training run.
