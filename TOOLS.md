# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## Google Workspace (gws)

- **Tool:** `gws` (official @googleworkspace/cli)
- **Auth:** OAuth2 — credentials stored in `~/.config/gws/creds-<account>.json`
- **Account Switching:** Use `GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE` env var

### Accounts

| Account | File | Use Case |
|---------|------|----------|
| sh0terb@gmail.com | `creds-sh0terb.json` | Personal |
| ronnie.white.jr.esq@gmail.com | `creds-ronnie.white.jr.esq.json` | Personal |
| rwhitejr@rwjesq.com | `creds-rwhitejr-rwjesq.json` | Work (RWJ Esq) |
| rwjassistant@gmail.com | `creds-rwjassistant.json` | Geoffrey (assistant) |

### Usage

```bash
# Geoffrey account (default for morning briefing)
GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE=~/.config/gws/creds-rwjassistant.json gws gmail +triage

# Work account (legal/calendar)
GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE=~/.config/gws/creds-rwhitejr-rwjesq.json gws calendar +agenda

# Personal account
GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE=~/.config/gws/creds-sh0terb.json gws gmail +triage
```

### Helper Commands (Preferred)

| Command | Description |
|---------|-------------|
| `gws gmail +triage` | Show unread inbox summary |
| `gws gmail +send --to X --subject Y --body Z` | Send email |
| `gws calendar +agenda` | Show upcoming events |
| `gws calendar +insert --summary X --from ISO --to ISO` | Create event |

### Notes

- **Note:** `gog` is deprecated. Use `gws` for all Google Workspace operations.
- Raw API commands (`gws calendar events list`) require GCP project IAM — prefer helper commands.
- Multi-account not yet native in gws (see upstream issue #78) — use env var workaround.

---

## Cameras

- (none configured)

## SSH

- (none configured)

## TTS

- (none configured)

---

Add whatever helps you do your job. This is your cheat sheet.