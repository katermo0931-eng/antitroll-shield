# Operator notes — experimental shadow pilot

Run `python3 demo.py` and `python3 -m unittest discover -v` in this directory.
The root README lists exactly what the local rules cover, what is skipped, and
the operational limitations. This is not a validated classifier, enforcement
system, or accepted live Telegram deployment.

Use a fresh local database. Incompatible state formats are rejected.

## Before running a consenting closed pilot

Follow [deploy/README.md](deploy/README.md). Provide a dedicated bot's token and
expected username, a 32+ byte random hexadecimal memory key, explicit chat IDs,
and optional unique per-chat/per-moderator keys in the private host environment.
Ordinary group delivery requires appropriate Telegram privacy settings; no
sanction permissions are needed. Moderators who receive private notifications
must start the dedicated bot privately. Use exactly one polling worker.

The local console is a trusted OS operator tool, not a multi-user web service.
Inspect pending decisions with `pilot_review.py pending --chat ... --moderator ...`,
using the scoped credentials. Review using the decision digest and next_revision
from the queue. An edited decision with stale feedback can reappear; a benign edit
can remove an active item, leaving prior decisions in the audit. Notice delivery
is conservative: an attempted send may not be retried if it fails or its outcome
is unknown. Follow the offline inspection instructions for ambiguous delivery.

## Data and retention

Local SQLite holds decision records, chat/message IDs, scoped pseudonymous
memory, feedback and hashes. No raw text or author ID is intended to be stored by
the core; evidence hashes are not anonymous and can be guessed. The local audit
chain does not prove authenticity and does not verify all other tables.
The pilot deadline persists across restarts and is at most seven days. Stop the
worker before offline erasure. The stop marker prevents restart, and notification
delivery checks stop/expiry before each send; an in-flight call cannot be recalled.
Unlinking database files does not securely overwrite storage or erase backups,
logs, or Telegram messages. Real host persistence and cleanup remain unverified.

## Optional semantic provider

Disabled unless ANTITROLL_SEMANTIC_OPT_IN explicitly equals yes. It requires a
private OPENAI_API_KEY, ANTITROLL_SEMANTIC_MODEL and ANTITROLL_SEMANTIC_MAX_CALLS.
It can send community message and reply text externally; only enable with
separate authorization for that processing and expense. Its persistent attempt
cap is not a budget guarantee. The provider reserves attempts outside the Core
write transaction even when both share one SQLite database. The decision commit
rechecks the event and reply context. Completed replays reuse the cached
decision; concurrent ingestion is unsupported (one worker). Provider errors fall
back to local signals without sanctions. Only synthetic/mock transport has been
tested; no guarantee of accuracy, API availability, or injection immunity.

Support is not guaranteed. Do not use this experiment for automatic penalties or
as the sole moderation channel.
