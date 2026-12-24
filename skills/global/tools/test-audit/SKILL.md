---
name: test-audit
description: Review tests for gaps, duplication and implementation coupling before consolidating or removing coverage.
disable-model-invocation: true
---

# Test Audit

Report findings unless authorized to edit. For [subsystem campaigns](CAMPAIGN.md), start with the campaign procedure.

## Authoring gate

Review existing cases for the behavior together. Extend an existing test first. Keep distinct scenarios visible, share repeated steps and leave unrelated tests alone. Ask what wrong implementation would still pass. Test the caller if a helper passes while the caller is broken.

For a fix, cite a test that fails on the original defect and passes after repair, or add the cheapest regression that does. Report unavailable baseline proof. For user-visible changes, repeat the affected flow and recovery with the same inputs. A demonstration need not become a permanent test.

Check behavior before repairing a refactor failure. Preserve the contract, not the old implementation.

- Exercise the caller-visible contract through its production owner. Use fixed,
  synthetic external I/O and independent expected values. State what remains
  unproven. Prefer the cheapest layer that catches the failure.
- Measure changed test files separately with one worker where supported.
  Report wall time and available CI cost against the project’s test budget.

## Junk patterns

Check names and negative controls. Reject circular expectations, mocks that supply the answer, implementation coupling, duplicate proof and test-only seams. See [audit examples](references/audit.md#junk-patterns).

## Retention bar

Apply the [independent contract checks](references/audit.md#retention-bar) before removing coverage.

## Audit and validation

Before editing, check owners, callers and history. Follow [candidate evidence and validation](references/audit.md#candidate-evidence). Remove obsolete seams with their tests. Follow the [proof policy](#proof-policy) and the project's local review process before publication.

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
