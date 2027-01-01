# Known limitations

- The included workflow adapter is synthetic; no real payment, notification, cloud, robotics, industrial, aerospace, or orbital integration exists.
- SQLite tenant scoping is a local access-control demonstration, not production authentication or authorization.
- Evidence is tamper-evident through SHA-256 hash chaining, but it is not signed by an external identity provider and does not prevent database replacement by an attacker with full filesystem access.
- Non-compensatable external effects block automatic rollback and require an external human runbook.
- Plan action and input-size limits are implemented; database retention, quota management, and distributed resource scheduling are not implemented.
- Recovery after a crash between a recovery-action record and its completion record relies on idempotent replay; complex adapter-specific failures require additional testing.
- The local benchmark is tiny and noisy. RECOIL was slower than the manual baseline in the measured recovery path; no latency advantage is claimed.
- Human review effort was not observable and is marked NON_TESTE.
- External competitive superiority is UNVERIFIED; no comparative external benchmark was run.
- Production readiness, customer ROI, willingness to pay, and market adoption are not established. Commercial status is WTP_UNVERIFIED.
- The ZIP cannot contain its own final SHA-256 without changing the ZIP. `RELEASE_HASH.txt` hashes the release manifest; the ZIP hash is delivered in `PZ-ZAI-BLACK-DIAMOND-INVENTION-002.zip.sha256` and the pull request report.
