# K2/K3 independent review

Scope: read-only review of `src/catalystkb/prototype.py`, `src/catalystkb/offline.py` MockProvider, CLI integration, task ledger and authorization. No `.catalystkb`, literature assets, or extraction outputs were opened. The authorized boundary is local deterministic/mock engineering; M2 remains pending separate real-model authorization and original verification.

## Findings

1. **High: quantity parsing has corrupted missing/range literals.** `reported_quantity` at `prototype.py` uses a malformed regex character class for range separators and malformed string literals in the missing-value set (the source renders as mojibake, e.g. `鈥`). The frozen probe may reject valid ranges or classify intended missing markers incorrectly. Normalize source encoding and explicitly enumerate supported ASCII/Unicode dash and missing markers; add synthetic tests for each.

2. **Medium: unexpected provider exceptions escape the audit path.** `check_channel` catches only `ValueError`, `RuntimeError`, and `OSError` from `provider.extract`. An arbitrary provider exception (or malformed iterable raising during iteration) aborts `run` before an attempt record is persisted. For the current fixed MockProvider this is limited, but the stated provider boundary should convert provider failures into a quarantined failed attempt with safe diagnostics or explicitly constrain the adapter contract.

3. **Medium: replay audit validates fingerprints but does not validate full prior report structure/identity.** `_verify_prior` checks attempt ID, version, challenge case, source lineage, hashes and summarized counts, but does not validate prior channel names/report schema, candidate/evidence correspondence, or recompute semantic consistency of each report. Hashes detect accidental modification relative to stored data only if the stored hash itself is trusted; both are in the same writable JSON. This is suitable as engineering replay linkage, not tamper-evident audit evidence. Document that limitation or strengthen with schema/recomputation.

4. **Low: CLI error sanitization is inconsistent.** Prototype `OSError`/`KeyError` get generic text, but `ValueError` and `RuntimeError` expose exception strings. Current messages are mostly fixed, yet future failures could include local paths or payload-derived text. Use a prototype-specific safe error mapping.

5. **Scientific binding strengths:** record IDs are deterministic within source revision and anchor; same sample label is deliberately left `sample_instance_status=unresolved`; characterization records have unknown availability stage and no reaction link; metric basis/sampling window remain unknown; author text stance/conflict remain unassessed. These are conservative and avoid overclaiming identity or design-time availability. Exact structural equality plus unknown/duplicate rejection gives a useful mock regression check, but it only tests deterministic fixtures, not extraction quality or original truth.

6. **Quarantine/privacy strengths:** output is confined under private `.catalystkb/k2-k3`, attempt IDs are constrained, atomic exclusive writes are used, and provider errors do not emit provider text. Offline network context wraps the complete operation. These are appropriate for the authorized private mock run, subject to the error-path caveat above.

## Decision

Do not treat this prototype as M2 evidence. It can support M1-limited offline engineering only. M2 still requires separately approved actual-model execution and independent source verification, consistent with the decision log and task gates.

## Recheck (2026-11-30)

Reviewed the revised prototype, CLI, and `tests/offline/test_prototype.py` using UTF-8. Ran only the synthetic test module with `uv run pytest tests/offline/test_prototype.py -q`: **9 passed**. The fixture is invented and stored under pytest's temporary directory; no existing `.catalystkb` state, literature assets, or extracts were opened.

### Resolved from initial review

- Quantity parsing now explicitly supports hyphen/en dash/em dash/minus and `~` ranges while preserving literal precision; missing dash handling is explicit. Parameterized synthetic tests cover dash/minus variants and negative ranges.
- `check_channel` materializes provider output inside an exception boundary, so iteration failures become channel-level provider errors and the sibling channel proceeds.
- Prior-attempt correction recomputes the challenge response and reports deterministically and compares full channel reports, evidence fingerprints, counts, and response fingerprint before accepting replay.
- The prototype CLI catches and sanitizes expected state/preflight exceptions rather than exposing raw messages.

### Remaining observations

- `check_channel` still catches `Exception` broadly. This robustly isolates adapter failures but also converts programming defects in provider code to ordinary provider errors; acceptable for this mock-only boundary if the status is clearly retained (it is).
- Deterministic fingerprints are consistency checks, not tamper-evident signatures. The revised semantic recomputation closes the prior self-rehash gap for the fixed challenge, but an actor able to rewrite history and all dependent fields is outside the current threat model.
- The synthetic suite validates the prototype against the expected frozen miniature IR contract. It does not establish performance on real registered sources, model extraction quality, or independent source truth.

### Seat and configuration limitations

This was a read-only independent review seat. I did not edit implementation or run source-backed CLI commands. I did not independently verify the runtime model configuration or any actual model invocation; this seat covered only offline deterministic/mock behavior. No blocker remains for the authorized offline engineering review. M2 remains pending separately approved actual-model execution and original-source verification.
