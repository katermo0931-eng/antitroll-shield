# Security and privacy

This is a shadow-mode research release. A signal is not proof of intent or
wrongdoing, and no automatic sanctions are permitted.

## Report security issues privately

Use the distribution repository’s **Security → Report a vulnerability** form
rather than a public issue. If private reporting is unavailable, do not send
confidential details through public comments. Do not publish Telegram tokens, moderator keys,
API keys, private identifiers, messages or databases. Use minimal synthetic
reproductions, affected version and redacted expected/observed behavior. No
support or response SLA is guaranteed.

## Operator precautions

- Use a dedicated bot, explicit consent, and allowlisted groups/channels only.
- Set an explicit expected bot username; abort on mismatch, malformed token or
  active webhook. Keep secrets out of Git and restrict permissions on local state.
- Keep the optional external provider disabled unless authorized. The attempt
  cap does not guarantee a monetary cap; message and reply text may be sent out.
- Never grant delete/ban powers. Every decision is advisory and requires human review.
- Use one worker. Stop/deadline is checked before each review notification; an
  in-flight request cannot be recalled. Stop before manual erasure. File unlinking
  does not physically erase backups or Telegram messages.
- Operators are responsible for obtaining permission to process community data,
  protecting access to state/logs and managing retention and deletion.
- Local hashes/pseudonyms are not guaranteed anonymous. An unkeyed hash of short
  predictable text can be guessed. The audit-chain check is limited to its table.

See the root README for exact coverage and known pilot limitations; no live
integration, accuracy or host-persistence acceptance has been established.
