# AntiTroll Shield — 1.0 Early Access

Experimental self-hosted edition. Not accepted for live use.

## Features and reliability

- A failed answer to a late review button no longer blocks the polling cursor
  after the callback has been processed; the warning contains no token or text.
- Token syntax is checked before transport; HTTP client errors are sanitized.
- The optional semantic provider runs outside Core's SQLite write transaction
  on the shared database, with a stale-event/context recheck before commit.
  Completed replays reuse cached decisions; persistent attempt cap remains.
- Exact rule coverage, limitations and Telegram privacy-mode setup are documented.
- Local journal hashes use a versioned, domain-separated format.
  Use a fresh database; incompatible state formats are rejected.

## Acceptance and distribution

Run the offline demo and full test suite independently for this release.
Tests are synthetic, including fake provider and Telegram transports. Findings
on detection coverage, notification loss, captions/channel-authored messages,
edited benign messages, links and non-callback queue errors remain known limitations. No live Telegram or paid API calls were used in testing.

See LICENSE and NOTICE for distribution terms. No support guarantee.
