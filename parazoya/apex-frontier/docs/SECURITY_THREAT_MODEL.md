# Security and threat model

## Assets

- Mission objectives and task dependencies.
- Authority epochs, envelopes, agent identities, and revocation state.
- Evidence records, checkpoints, decision timeline, and recovery proofs.
- Verifier decisions, attestations, quorum state, and audit history.

## Adversaries and scenarios

The campaign suite covers normal execution, conflicting agents, compromised agents, false sensor evidence, correlated sensor bias, network partition, clock skew, delayed/replayed messages, resource exhaustion, concurrent failures, checkpoint corruption, partial observability, oracle disagreement, key rotation/revocation, human intervention, repeated recovery, and objective preservation.

## Controls implemented

- HMAC demo signatures and payload/hash verification for authority and evidence records.
- Mission, agent, action, epoch, expiration, and resource-envelope checks.
- Hash-chain and timeline tamper detection.
- Freshness, contradiction, replay, causal-parent, and quarantine handling.
- Independent OS-process verifier decisions and shared decision-hash quorum.
- Recovery proof obligations for failure visibility, checkpoint identity, causal parent, epoch, and non-self-attestation.
- Fail-closed restriction on invalid evidence, lost quorum, objective violation, or insufficient adaptive trust.
- Persistent failure history and explicit human authorization for resumption.
- Versioned schemas and interoperability envelopes.

## Residual risks

1. **Demo keys are public and hardcoded.** They provide tamper evidence for the demonstrator, not production authentication or secure key management.
2. **Common-mode host compromise is not solved.** Verifier processes share a host and proof channel.
3. **Expected sensor values are an allowlist.** Real sensors require calibrated models, provenance, and uncertainty treatment beyond this demonstrator.
4. **Fault injection is explicit and synthetic.** It does not prove resistance to every real fault or malicious implementation.
5. **The model checker is bounded and abstract.** It explores event sequences up to the selected depth; it is not a formal proof of the runtime.
6. **No secure boot, hardware root, TEE, safety computer, or operational key ceremony is implemented.**
7. **The dashboard is an offline report viewer.** It does not provide an authenticated operational control plane.
8. **No external communication or deployment is performed.** Integration with real systems would require new security review.

## Required production follow-up

Separate trust domains and credentials; hardware or safety-computer isolation where required; secure key lifecycle; independent IV&V; calibrated sensor models; common-mode failure analysis; operational threat modeling; and qualification against the applicable mission assurance requirements.
