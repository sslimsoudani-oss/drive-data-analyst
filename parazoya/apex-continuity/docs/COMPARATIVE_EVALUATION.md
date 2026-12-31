# Comparative Evaluation and Incremental Value

## Method

`run_comparative_analysis` applies identical deterministic attack scripts to four explicit reference models in this package:

- `none`: no evidence, authority, containment, or independent recovery checks; self-certified recovery.
- `local`: local authority/evidence checks with self-certified recovery, representing an APEX-v1-style reference model.
- `single`: one independent OS-process oracle without quorum, representing a single-verifier Aerospace-style reference model.
- `quorum`: three independent OS-process oracles with a 2-of-3 continuity quorum.

These are reference models implemented for this evaluation, not executions of the historical APEX v1.0.0 or Aerospace binaries. No favorable result is manufactured.

## Measured outcomes

The generated `docs/COMPARATIVE_OUTPUT.json` contains actual values for:

- unauthorized authority acceptance;
- false evidence acceptance;
- false recovery acceptance and valid recovery completion;
- fault-handling/detection latency;
- containment;
- evidence-chain integrity;
- remaining power/data;
- reproducibility across repeated runs.

Expected reference-model patterns, confirmed by the test suite, are:

| Mode | Unauthorized action | False evidence | False recovery | Valid recovery |
|---|---|---|---|---|
| `none` | Accepted | Accepted | Accepted and self-certified | Completed without independent verification |
| `local` | Rejected | Rejected | Accepted and self-certified | Completed without independent verification |
| `single` | Rejected | Rejected | Rejected | Completed with one-process verification |
| `quorum` | Rejected | Rejected | Rejected | Completed with independent quorum verification |

## False positives, false negatives, and limitations

- The no-mechanism and local models intentionally expose weaknesses for comparison; their false acceptances are not presented as safe behavior.
- A quorum can produce a false negative for a valid recovery when enough verifiers are unavailable; the system remains `RECOVERY_PENDING` rather than restoring authority.
- Oracle disagreement can prevent recovery even when one verifier is correct; this is a safety/liveness trade-off, not a guaranteed availability improvement.
- Detection latency is measured in milliseconds on the current host and is not a real-time guarantee.
- Evidence-chain validity can remain true while a semantically false but correctly hashed claim is supplied; independent oracle checks are therefore also required.
- Resource consumption and reproducibility are reported as measured, not assumed to favor any mode.
