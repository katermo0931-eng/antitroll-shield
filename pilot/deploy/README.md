# Linux/systemd closed pilot setup (experimental)

These deployment units have not been independently installed or live-tested.
They require Linux with systemd, Python 3, util-linux flock, a dedicated antitroll
system account, root-owned code in /opt/antitroll, and a private root-only
/etc/antitroll/pilot.env (0600). Do not set ANTITROLL_DB in that environment file;
the supplied service sets the state path. See pilot.env.example. On Windows,
these units are not directly usable; a separate tested installation method is
still needed. No Docker/WSL or Windows installation has been accepted.

## Telegram privacy and permissions

Use a dedicated bot in an explicitly consenting test group. Bots with default
group privacy mode do not receive all ordinary messages. For this pilot, open
BotFather, select the dedicated bot, adjust Group Privacy / `/setprivacy` to
disable privacy mode, then remove and re-add the bot to the group for the change
to take effect. Verify ordinary text delivery with an authorized synthetic
message before relying on monitoring. Alternatively, administrator status can
enable group delivery, but grant only necessary permissions; never grant delete
or ban powers. The code has no sanctioned actions. For broadcast-channel posts
or comments, verify the appropriate allowlisted group/channel separately.
See https://core.telegram.org/bots/faq and https://core.telegram.org/bots/features.
Telegram retains unreceived updates for a maximum of 24 hours; outages can create
gaps (https://core.telegram.org/bots/api#getting-updates).

## Private configuration and service

Populate the token, ANTITROLL_EXPECTED_BOT_USERNAME, memory key, explicit chat IDs
and optional scoped moderator keys on the host only. Token format is numeric
bot ID, colon, then URL-safe secret characters; whitespace is rejected before
any API call, without printing the token. Never paste secrets into Git or logs.
Use the known intended bot, not an active webhook. The optional semantic provider
is not required and is disabled by default. Keep a single polling worker.
Each moderator must start the bot privately before receiving review notices.

On an authorized test host, install the units into /etc/systemd/system and run
daemon-reload. Only when the operator is ready for the consenting closed test,
enable --now antitroll-cleanup.timer and start antitroll.service. Both units
share an exclusive lock; cleanup skips if a worker is active. Stop service
before manual cleanup. To halt, stop service and create
/var/lib/antitroll/pilot.sqlite.stop owned by antitroll. The timer catches up
after restart, not while powered off.

Verify real bot identity, allowlist, ordinary message delivery, private review,
stop, persistent expiry and cleanup before claiming operational acceptance.
Backups and Telegram messages are outside local erasure scope. No support,
reliable delivery, or production readiness is guaranteed.
