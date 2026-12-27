# AntiTroll Shield — Early Access

Experimental, self-hosted Telegram moderation assistance in **shadow mode**.
Possible harm is a signal for human review, never a finding of intent or guilt.
There are no automatic sanctions: no message deletion, bans or restrictions.
Neither real Telegram operation nor real-world detection accuracy has been accepted.

## Try it offline

Python 3.9+ (standard library only). From the repository root:

```sh
cd pilot
python3 demo.py
python3 -m unittest discover -v
```

The demo uses a disposable database and synthetic messages; no token, Telegram
connection, external provider, or permanent database is needed. It demonstrates
specific behavior, not an accuracy estimate or a live pilot.

## Exact coverage of the local rules

After Unicode NFKC normalization, case folding and trimming, the local engine
matches the following literal phrases at word boundaries:

| Review signal | Exact phrases |
| --- | --- |
| Direct insult | `you are an idiot`, `you are stupid`, `ты идиот`, `ты дурак` |
| Possible threat (urgent human review) | `i will kill you`, `я тебя убью` |
| Standalone insult (whole message, optional trailing punctuation) | `идиот`, `дурак`, `idiot`, `moron` |

A known reply in the same community can make a standalone insult a direct-insult
signal; otherwise it is ambiguous. A limited reporting-word/quotation heuristic
can suppress quoted direct insults, but never suppresses a threat phrase. Limited
self-reference patterns are observations, not sanctions. The engine is not a
general language classifier and does not infer a person's intention.

### What the current version does not cover

- Alternate wording, most abuse and harassment, other languages, indirect
  insults, sarcasm, complex quotation/negation, and many obfuscations. It can miss
  real threats and flag innocent messages. The exact phrase list is intentionally
  small; no real-world precision, recall or detection-rate claim is made.
- Coordination, bot farms, cross-community patterns or identity verification.
  Local pseudonymous repeated-signal counts are not proof of coordinated abuse.
- Media captions, images, videos, voice, stickers, files and other non-text
  payloads; the current adapter can skip channel-authored messages when Telegram
  represents the sender as a bot. Other bot messages, private chats outside the
  allowlist, deleted messages and changes not delivered to this bot are not seen.
- Historical backfill, content during a sufficiently long outage, or full group
  coverage when Telegram privacy mode prevents ordinary message delivery.
  Telegram retains undelivered updates for at most 24 hours; outages can cause
  irreversible gaps. Group-to-supergroup ID migration is not handled automatically.
- Alerts are not guaranteed: a rejected or ambiguous send can be lost, notices
  contain message/community identifiers rather than direct links, and an edit
  to a benign-looking message removes its active review item (prior decision
  remains in the audit table). A non-callback malformed/conflicting update can
  still block processing. These are outstanding operational pilot limitations.
- No external audit anchor, no guarantee of audit authenticity or complete
  database integrity. Unkeyed evidence hashes can be guessed for short messages;
  hashes and pseudonyms are not anonymization.
- Start with a fresh local database. Only the supported database format is
  accepted; never overwrite another database.
- No proof of accuracy, real Telegram integration, external install, continuous
  service, production readiness, or support SLA.

If explicitly configured, the optional semantic provider can add unverified
review signals. It is disabled by default, unvalidated on live APIs and real
data, and not required for any offline demonstration. It can send message and
reply text externally; the attempt cap is not a monetary guarantee. Keep it
disabled unless that processing and cost are separately authorized.

## Controlled Telegram pilot (not cleared for launch)

Use a dedicated bot and consenting, explicitly allowlisted community. Set its
token, expected username, private memory key and chat IDs in the private host
environment. Configure scoped moderator keys only for trusted reviewers.
Never put tokens or data in Git. For ordinary group messages, see the Telegram
privacy-mode step in the [deployment guide](pilot/deploy/README.md): disable
privacy mode for the dedicated bot via BotFather and re-add it to the consenting
group. Do not grant deletion or ban permissions. Run one polling worker and no
active webhook. Do not expect real coverage without a live, accepted test.

Read [operator notes](pilot/README.md), [security and data](SECURITY.md), and
[release notes](RELEASE_NOTES.md). Run only one Python polling worker for the same bot.

## Community feedback

[Rate AntiTroll Shield or suggest an improvement](https://github.com/katermo0931-eng/antitroll-shield/issues/new?template=product-feedback.yml).

Feedback is voluntary and public. Use synthetic examples only; never submit private
messages, personal data, chat IDs or credentials. For vulnerabilities, follow
[SECURITY.md](SECURITY.md). Feedback informs reviewed improvements and regression
tests; it does not automatically change moderation rules.

## License

This edition uses the Apache License, Version 2.0; see
[LICENSE](LICENSE) and [NOTICE](NOTICE). Self-hosting is free to use; any optional
external provider or host is separately managed by the operator.
No support is guaranteed.
