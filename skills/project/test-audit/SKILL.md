---
name: test-audit
description: "Writing/changing/reviewing/sweeping tests: reject duplicate or implementation-coupled proof; remove test-only production seams."
disable-model-invocation: true
---

# Test Audit

- Review-only: report findings. With edit authority, remove low-value tests by owner, not by quota.
- Whole-subsystem campaign: read [CAMPAIGN.md](CAMPAIGN.md) first.

## Authoring gate

A new function alone needs no new test. Name a credible failure existing coverage misses. Extend an existing test first. Skip runtime assertions that only repeat a type guarantee.

If a helper passes with a broken caller, test the caller. If a test needs many internal mocks, try the next public interface or reconsider the design before adding scaffolding. Avoid test-only exports, flags, wrappers and injection hooks.

- Exercise the caller-visible contract through its production owner. Use fixed,
  synthetic external I/O and independent expected values. State what remains
  unproven. Prefer the cheapest layer that catches the failure.
- Measure changed test files separately with one worker where supported.
  Report wall time and available CI cost. Aim for under five seconds per file.
  Above 30 seconds, explain why a cheaper test cannot cover the contract.
- Regressions must fail pre-fix for intended reason, pass after repair; report
  unavailable baseline proof.
- If a refactor breaks a test, check for a real behavior change first. If the contract still holds, fix the test rather than preserving the old implementation.

## Junk patterns

Reject assertions that copy the subject, mocks or fixtures that supply the result, implementation coupling, duplicate proof and test-only seams. Check names and negative controls against the intended behavior. For audits use the [full checklist](references/audit.md#junk-patterns).

## Retention bar

- Keep independent API, SDK, protocol, config, migration, storage, security,
  platform, default, prompt-byte, generated-language, package, release,
  architecture, observable-ordering contracts. Static/slow ≠ disposable.
- Source inspection must survive identifier-only refactors and guard independent
  user-facing contract.
- Baseline failures may be bugs to repair, not tests to delete.

## Audit and validation

- Before audit edit: read [candidate evidence and workflow](references/audit.md#candidate-evidence);
  inspect full owners/callers/history; record remaining proof before deletion.
- Delete obsolete production seams with their tests.
- Apply the [proof policy](#proof-policy) to every change.
- Before publication, review the final diff using the project's local review
  process. Resolve actionable findings and recheck affected behavior.
- Report causes, retained contracts, proof/cost, production versus test LOC,
  follow-ups. Commit/push/land only with task authority.

## Proof policy

- Read applicable repository instructions, test configuration and CI jobs to
  identify the actual commands. Keep the checkout unchanged while tests run.
- Run changed tests, owner and sibling suites, then focused type, lint and
  formatting checks where available. Preview the scope of change-based checks
  before running them. Use [audit validation](references/audit.md#validation-and-handoff)
  for deletions.
- Reuse passing results for unchanged inputs. Investigate failures before
  retrying. Expand coverage for changed inputs, failures or specific risks.
- Use CI or an authorized compatible host for broad, expensive or platform-specific
  checks. Report unavailable checks as pending. Verify required builds and CI
  results against the candidate commit before claiming readiness. Skips and
  results for another revision leave a gap.
