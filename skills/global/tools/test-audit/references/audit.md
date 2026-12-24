# Audit workflow

For new or replacement tests, use [regression selection](../SKILL.md#authoring-gate).

## Junk patterns

Reject new matches unless [retention bar](#retention-bar) identifies independent
contract. Audit existing matches:

- Assertion-free probes, self-comparisons, identity copiers, subject-generated
  expected values.
- Copied inventories/manifests/export lists; exact source/import/string greps.
- Private predicate/call-shape tests duplicating boundary proof; repeated
  invocations/provider-local replays of shared helpers.
- Test-only exports/globals/wrappers; production paths called only by tests.
- Mocks implementing asserted behavior or pretending distinct APIs match.
- Fixtures supplying receipts, admission, callback ordering owner should produce;
  persistence asserted against store path never writes.
- Capability flags asserted instead of promised delivery/acknowledgement.
- Negative controls passing on unrelated guard or unreachable rejection.
- Names promising behavior inputs/assertions never exercise.

## Retention bar

Keep independent API, SDK, protocol, config, migration, storage, security,
platform, default, prompt-byte, generated-language, package, release,
architecture and observable ordering contracts. Slow or static alone doesn’t
justify removal.

Keep source checks only as the cheapest independent guard of user-facing keys,
bytes or paths. They must survive identifier-only refactors. Reproduce baseline
failures and repair the owner rather than deleting the test.

## Candidate evidence

- Before editing: read full test, production owner, entry point, callers,
  callees, siblings, overlapping proof, CI routing, history. Dependency-backed
  claims: inspect dependency source/types. Read root/scoped instructions.
- Record each candidate's:
  - Exact name/location + detectable failure.
  - Non-test callers of covered production/support seam.
  - Stronger remaining owner proof, or why none needed.
  - History/reason it exists + deletion it unlocks.
  - Risk + focused validation command.
- Missing evidence: no deletion. Discovery read-only; report before edits.
  Prefer few high-confidence candidates. Parallel discovery may split independent
  owners.
- Delete obsolete seams/dead paths; move retained regressions to owner;
  consolidate generic package/dependency contracts.
- Never add replacement implementation tests
  or turn uncertainty into cleanup.

## Validation and handoff

- Follow the [proof policy](../SKILL.md#proof-policy).
- Removed source greps/plan assertions: exercise owning executable/dry-run.
- Run targeted format, `git diff --check`. Before landing removal batches, run the project's
  unused dependency, file and export checks. If tooling is missing, trace
  remaining references, including dynamic loads, fixtures and CI entry points.
  Report any gaps before removing potentially shared support.
- Inspect `git diff --numstat`.
- Report causes, removed categories/seams, retained false positives, proof/cost,
  production versus test/support LOC, PR state, follow-ups.
- Commit/push/land only when authorized through native maintainer workflow.
  Refresh from the target branch + rediscover before another audit batch.
