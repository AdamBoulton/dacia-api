# AGENTS.md — AI agent notes

Unofficial notes + CLI for the My Dacia (Renault Wired/Kamereon) API.

## Rules

- Auth: Gigya login → `accounts.getJWT` → send `apikey` **and** `x-gigya-id_token: <JWT>`.
  Never use `Authorization: Bearer` (401). No `apikey` → 403.
- JWT lives 15 min: re-login per run (with the remembered-device cookies `gmid`/`ucid`
  there is no TFA prompt; without them the account asks for an e-mail code).
- Device ids / accountId / vin cache: `~/.config/dacia-api/device.json` (never commit).
  Credentials come from env `DACIA_EMAIL` / `DACIA_PASSWORD`.
- Read-only first: `python src/dacia_api.py state`. POST commands are untested —
  confirm with the user before firing one.
- This car (Dacia Spring, GB) returns 403 on charge-mode/charging-settings/
  charge-schedule and 404 on lock-status/pressure/res-state — that is normal.
- `data/sample_state.json` is sanitised (VIN, reg, location, ids replaced with placeholders) —
  keep it that way when adding samples; this repo is public.
