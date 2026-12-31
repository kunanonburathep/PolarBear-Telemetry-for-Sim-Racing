# Privacy and security

PolarBear Telemetry is an experimental **local-network** dashboard. It does not require an external AI API or cloud account for operation. Its HTTP and UDP listeners are not authenticated, so use it only on a trusted home network. Do not port-forward or expose the server to the internet.

## Local data

- `settings.local.json` stores the selected game and PS5 IPv4 address on the local Mac.
- `sessions/` stores lap recordings. CSV exports and raw captures may contain private telemetry.
- Backups and settings are intentionally excluded from Git. Never force-add these files or paste them into public tickets, screenshots or logs.
- The sample settings file contains no device-specific information.

## Reporting a problem

Use GitHub Issues for non-sensitive bug reports. Include the game version, packet format and steps to reproduce, but redact console/Mac IPs, account information, filesystem paths and session identifiers where relevant. For a suspected security vulnerability, use GitHub's private vulnerability reporting facility if enabled; do not post actual credentials or exploit details publicly.

## Before contributing

Run the repository's tracked-file privacy check and review staged changes manually. Configure a GitHub-provided noreply commit email if you do not want to publish your personal email in Git metadata. The check is not a comprehensive secret scanner.
