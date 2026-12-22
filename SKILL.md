---
name: dacia-api
description: Unofficial read-only CLI and documentation for the My Dacia / Renault Wired (Kamereon) EV API.
---

# Dacia API Skill

Use this skill when checking telemetry for a Dacia EV (e.g. Dacia Spring) through the My Dacia / Renault Wired (Kamereon) backend using the zero-dependency `dacia-api` CLI.

## Install

```bash
pip install git+https://github.com/AdamBoulton/dacia-api.git
```

## Required Environment

- `DACIA_EMAIL` and `DACIA_PASSWORD` (required only for first login or when the cached 15-minute JWT expires)
- Optional: `DACIA_COUNTRY` (default `gb`), `DACIA_GMID`, `DACIA_UCID`, `DACIA_ACCOUNT`, `DACIA_VIN`

Device cookies (`gmid`/`ucid`), cached JWT (`jwt`/`jwt_exp`), and discovered `accountId`/`vin` are stored atomically in `~/.config/dacia-api/device.json` with mode `0600`. Passwords are never saved.

## Commands

```bash
dacia-api login                         # One-time device trust (prompts for 6-digit e-mail TFA)
dacia-api state --json --days 7         # Read-only structured telemetry & charge history
dacia-api get '/commerce/v1/...'        # Authenticated raw GET request
dacia-api logout                        # Clear cached JWT while keeping device trust
```

## Guardrails

- **Headers:** Always send both `apikey` and `x-gigya-id_token: <JWT>`. Never send `Authorization: Bearer` (returns `401`).
- **Read-only default:** POST/control actions are untested and disabled in the CLI; always confirm with the user before sending any state-changing request.
- **Expected Dacia Spring GB responses:** `403` on `charge-mode`, `charging-settings`, `charge-schedule`, `battery-inhibition-status`; `404` on `lock-status`, `pressure`, `res-state`.
- **Full reference:** See `README.md`, `AGENTS.md`, `docs/auth.md`, and `docs/endpoints.md`.
