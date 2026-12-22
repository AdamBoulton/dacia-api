<p align="center"><strong>My Dacia API (unofficial)</strong><br/><em>Gigya + Renault "Wired" (Kamereon) vehicle API notes and a zero-dependency Python CLI.</em></p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-0ea5e9.svg" />
  <img alt="Zero dependencies" src="https://img.shields.io/badge/runtime%20deps-0-10b981.svg" />
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue.svg" />
</p>

Unofficial documentation and tooling for the backend of the **My Dacia** Android app
(`com.dacia.mydacia.one.fr`, version 6.17.2) — the Renault group "Wired" / Kamereon API.
Not affiliated with, endorsed by, or sponsored by Dacia or Renault. Use it on your own
account and car, and respect their terms.

## What you get

- **The auth flow that actually works**: Gigya login → e-mail TFA (`accounts.tfa.*`) →
  `accounts.getJWT` → the API wants **`apikey` + `x-gigya-id_token: <JWT>`**
  (`Authorization: Bearer` is rejected with 401 — the usual gotcha).
- **Verified endpoints** — live state reads: `battery-status`, `cockpit`, `location`,
  `hvac-status`, `hvac-settings`, `charges`, `details`, `contracts`, kcm `ev/settings`,
  kcm `ev/soc-levels`, `accounts/{id}/vehicles`, `persons/current`.
- **A map of what fails and why** — 403 on charge-mode/charging-schedule, 404 on
  lock-status, which params each endpoint requires.
- **96 path templates** extracted from the APK: [`data/endpoint_templates.txt`](data/endpoint_templates.txt)
- **A zero-dependency CLI** — `python src/dacia_api.py state` prints the car's state.

Details: [`docs/auth.md`](docs/auth.md) · [`docs/endpoints.md`](docs/endpoints.md)

## CLI

```bash
export DACIA_EMAIL='you@example.com' DACIA_PASSWORD='...'
python src/dacia_api.py login      # one-time, asks for the e-mail code
python src/dacia_api.py state      # read-only telemetry summary
python src/dacia_api.py get '/commerce/v1/accounts/<id>/vehicles?country=gb'
```

Device ids, accountId and VIN are cached in `~/.config/dacia-api/device.json`
(mode 600; never the password). Standard library only — no `pip install`.

## Repo layout

- `docs/auth.md` — Gigya login, TFA, getJWT, required headers
- `docs/endpoints.md` — verified endpoints, required params, error map
- `data/endpoint_templates.txt` — 96 `/commerce/v1/...` path templates from the APK
- `data/sample_state.json` — sanitised example responses (VIN, reg, location, ids replaced)
- `src/dacia_api.py` — stdlib-only CLI
- `AGENTS.md` — short rules for AI agents working in this repo

## Notes / limits

- Commands (POST actions such as `actions/hvac-start`, kcm `charge/start`,
  `ev/settings` writes) are **not tested yet**.
- The car these notes were verified on (Dacia Spring) returns 403 for `charge-mode`,
  `charging-settings`, `charge-schedule`, `battery-inhibition-status`; 404 for
  `lock-status`, `pressure`, `res-state`.
- Never commit credentials or `~/.config/dacia-api/device.json`.
