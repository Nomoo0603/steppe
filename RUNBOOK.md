# Local operation
From this repository directory, use the commands in README.md. No installation, network or secrets required. Target Python 3.11+; verified Python 3.14.7 on arm64.
Use a fresh `--out` directory for each demo. Existing databases are intentionally preserved rather than overwritten.

Artifacts: contract.json, dataset.json, model.json (fully inspectable learned weights), calibration.json, engine.sqlite3 (state/events/checkpoints), outputs.json and receipt.json. Retain them together for independent verification. Demo approval is limited to the zero-charge local adapter.

For interactive recovery via Python: open `Engine(database_path)`, inspect `get(run_id)`, then call `execute(run_id)` only if approved/running. `cancel(run_id)` is terminal. A running lease must expire before another worker can acquire its item. Retry limit is contract-bound. Failed/canceled runs do not restart; submit a new contract ID.

Tests inject faults explicitly; the production inference function itself is learned classification. No fake progress, cloud calls or credentials are used.

Remove a local run by deleting its whole output directory after closing database connections. The operator owns files; there is no hosted deletion service. Keep non-sensitive data only. Never expose this library directly to untrusted clients: authentication, tenant isolation, generalized model validation and service limits have not been implemented.

Git status: local repository only, no remote. Do not push or publish without authorization. A remote repository is not needed to run this milestone.

Troubleshooting: unsupported contract/configuration fails closed; missing/paid provider evidence blocks qualification; expired deadline blocks planning/execution. `verify` checks receipt integrity; use `verify_bundle` for saved model/dataset reproduction. These are unsigned records, not remote attestation.
