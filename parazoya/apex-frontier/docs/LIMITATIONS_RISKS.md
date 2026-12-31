# Known limitations and unresolved risks

## Demonstrator limitations

- The mission planner is a deterministic dependency graph, not a general autonomous AI planner.
- The digital twin uses synthetic scalar resources and sensor states, not orbital mechanics, physics, or calibrated spacecraft models.
- Verifier processes are separate OS processes on one host, not independent hardware or safety computers.
- Demo HMAC keys are public and hardcoded; production cryptography and key management are absent.
- The oracle uses an expected sensor-value allowlist and simple uncertainty values.
- The model checker explores bounded abstract event sequences, not the full Python runtime.
- Reference comparisons use new explicit models, not historical APEX package binaries.
- The dashboard is a static offline report viewer; it is not an authenticated operational control system.
- No external network, deployment, actuation, operational mission access, or customer contact occurred.

## Unresolved risks

- Common-mode host or proof-channel compromise.
- Byzantine behavior beyond the injected fault modes.
- Sensor correlation and calibration errors outside the simple uncertainty model.
- Key compromise outside the demonstrated rotation/revocation scenario.
- Integration semantic drift across independently versioned products.
- False confidence from a passing bounded model check or passing tests.
- Unverified market demand and willingness to pay.

## Maturity levels must remain separate

| Level | Status |
|---|---|
| Demonstrator complete | Yes, for the documented offline scope |
| Engineering validated by this package's tests | Yes, with the reported limits |
| Independently qualified | No |
| Formally verified | No; bounded model checking only |
| Aerospace standards compliant | No claim |
| Flight ready | No claim |
| Commercially ready | No; `WTP_UNVERIFIED` |

## Future evolution roadmap

1. Replace demo keys with separately managed credentials and an explicit key lifecycle.
2. Add independent trust domains and evaluate hardware/safety-computer isolation.
3. Add calibrated sensor and uncertainty models with common-mode analysis.
4. Expand the planner to hierarchical mission decomposition and replanning with verified objectives.
5. Increase model-checking depth or use a suitable formal method with documented assumptions.
6. Add independent IV&V and requirements traceability for a defined qualification program.
7. Validate interoperability against real versioned product interfaces without merging product baselines.
8. Conduct external prior-art and market evaluation before making differentiation or WTP claims.
