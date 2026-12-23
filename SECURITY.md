# Security reports

Use GitHub private vulnerability reporting under Security → Report a vulnerability if enabled. Otherwise open a minimal issue requesting a private channel. Omit private datasets, credentials and sensitive traces. Report the release, runtime and impact. Only the latest stable release receives fixes.

The MCP service uses local stdio. It accepts structured filters over a fixed read-only database. Only open databases built locally with the ingestion command. Do not expose stdio over a network or connect sensitive data to an untrusted client.
