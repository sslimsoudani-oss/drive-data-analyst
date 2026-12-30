# Future Mistral deployment contract

This document is a contract only. No Mistral Cloud deployment has been performed, and no paid resources have been requested.

## Proposed agent

- Name: `drive-data-analyst`.
- SDK: Mistral Agents SDK, managed deployment from a pushed GitHub commit.
- Identity: OBO, using the session user's Google Drive connection.
- Environment: no sandbox and no bash, file, Python, or arbitrary-code tool for the model.
- Drive tools: allow only `get_file_metadata` and `download_file_content`; deny create, update, delete, and every unlisted tool.
- CSV tools: fixed deterministic implementations of load, describe, filter, and aggregate operations.
- Session: durable analytical session metadata with dataset SHA-256, result hashes, and stale-result markers.
- Limits: CSV only, 5 MB, 100000 rows.

## Future prerequisites

A future deployment would require an eligible Mistral plan, Workflows access, GitHub App access to the repository, and the user's Drive connector authorization. These are not prerequisites for the local-first build and are not being requested now.

## Future interaction

After an authorized future deployment, the documented interaction would be `mistral agents chat drive-data-analyst` or the chat link printed by `mistral agents deploy`. Follow-up messages must reuse the same session ID to retain analytical context.
