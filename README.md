<p align="center">
  <img src="assets/banner.jpg" alt="Dacia API banner" width="100%" />
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Dacia API logo" width="84" height="84" />
</p>

<h1 align="center">dacia-api</h1>

<p align="center">
  <strong>Unofficial documentation, endpoint inventory, and zero-dependency Python CLI for the My Dacia / Renault Wired (Kamereon) API.</strong>
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-34d399?style=flat-square" />
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-zero%20(stdlib)-22d3ee?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-64748b?style=flat-square" />
</p>

---

## Your Car. Your Rules. Go Beyond the Official App.

`dacia-api` unlocks the same live backend behind the **My Dacia** mobile app (`com.dacia.mydacia.one.fr`, Renault Wired / Kamereon) and hands you a clean, **zero-dependency Python CLI** — so you own your car's data, automations, and experience instead of being locked inside the official app.

### What You Can Build & Do With It
- **Build custom dashboards & wall displays:** Put live battery level, range, and charge status on Home Assistant, smart-home tablets, or embedded screens.
- **Create your own mobile app or workflow:** Design a faster, cleaner car interface tailored strictly to the features and layout you care about.
- **Automate hands-free routines:** Trigger off-peak charging reminders, range checks, and scheduled scripts automatically via cron or webhooks.
- **Connect AI assistants & agents:** Feed structured `--json` vehicle data into voice assistants, coding agents, or local LLMs (includes drop-in [`AGENTS.md`](AGENTS.md) and [`SKILL.md`](SKILL.md)).

### Live API Capabilities (Read-Only Verified)
- **Battery & charging state:** Live SoC percentage, estimated range, plug status, charging state, remaining charge time, and recent charge sessions with energy recovered (`kWh`).
- **Climate & EV schedules:** HVAC status and thresholds, preconditioning target temperature, weekday/weekend charge programs, and `socMin`/`socTarget` levels.
- **Location & mileage:** Total odometer mileage (`cockpit`) and last reported GPS coordinates (`location`).
- **Raw endpoint access:** Authenticated `GET` requests to any `/commerce/v1/...` Kamereon path via `dacia-api get`.
- **One-time device trust & JWT caching:** Handles Gigya e-mail TFA once per device (`gmid`/`ucid`), caches the 15-minute JWT atomically (`0o600`), and auto-discovers your `MYDACIA` `accountId` and `VIN`.

> **Disclaimer:** Unofficial community project. Not affiliated with, endorsed by, or sponsored by Dacia or Renault Group. Use only with your own account and vehicle.

---

## Quick Start

### Install

```bash
pip install git+https://github.com/AdamBoulton/dacia-api.git
```

Or run directly from a clone with zero dependencies:

```bash
git clone https://github.com/AdamBoulton/dacia-api.git
cd dacia-api
pip install -e .
```

### Authenticate & Read Telemetry

```bash
export DACIA_EMAIL='you@example.com'
export DACIA_PASSWORD='your-password'

# One-time device login (prompts for the 6-digit e-mail TFA code on first run)
dacia-api login

# Read-only telemetry summary
dacia-api state

# Full structured JSON output (last 14 days of charge history)
dacia-api state --json --days 14

# Raw authenticated GET request
dacia-api get '/commerce/v1/persons/current?country=gb'

# Clear cached JWT while keeping remembered device cookies
dacia-api logout
```

### Environment Variables

| Variable | Required | Description |
| --- | --- | --- |
| `DACIA_EMAIL` | Yes (on login) | My Dacia account e-mail address |
| `DACIA_PASSWORD` | Yes (on login) | My Dacia account password |
| `DACIA_COUNTRY` | No | ISO country code (default: `gb`) |
| `DACIA_GMID` | No | Optional Gigya remembered-device `gmid` cookie override |
| `DACIA_UCID` | No | Optional Gigya remembered-device `ucid` cookie override |
| `DACIA_ACCOUNT` | No | Optional `MYDACIA` account ID override (auto-discovered if omitted) |
| `DACIA_VIN` | No | Optional vehicle VIN override (auto-discovered if omitted) |

Config cache location: `~/.config/dacia-api/device.json` (written atomically with mode `0600`). Passwords are **never** stored on disk.

---

## Key Auth Gotcha

The Renault Wired / Kamereon gateway requires **both**:
1. `apikey: YjkKtHmGfaceeuExUDKGxrLZGGvtVS0J`
2. `x-gigya-id_token: <JWT>`

Do **not** send `Authorization: Bearer <JWT>` (returns `401 err.func.wired.unauthorized`). See [`docs/auth.md`](docs/auth.md) for the complete flow.

---

## Repository Layout

```text
.
├── assets/
│   ├── banner.jpg              # Hero banner artwork
│   └── logo.svg                # Original SVG project emblem
├── data/
│   └── endpoint_templates.txt  # Cleaned /commerce/v1/... endpoint inventory
├── docs/
│   ├── auth.md                 # Gigya login, e-mail TFA, JWT & required headers
│   └── endpoints.md            # Verified read endpoints, query params & error map
├── examples/
│   └── state.sample.json       # Scrubbed synthetic telemetry output example
├── src/dacia_api/
│   ├── __init__.py             # Package exports & version
│   └── cli.py                  # Zero-dependency stdlib CLI
├── tests/
│   └── test_dacia_api.py       # Unit tests for config, env overrides, JWT cache & state fetch
├── AGENTS.md                   # Concise instructions for AI coding agents
├── CHANGELOG.md                # Release history
├── CODE_OF_CONDUCT.md          # Community standards
├── CONTRIBUTING.md             # Development & PR guidelines
├── LICENSE                     # MIT License
├── pyproject.toml              # Package metadata & console script entry point
└── SECURITY.md                 # Security & responsible disclosure notes
```

## Using with an AI Agent

Point your coding agent at this repo (especially [`AGENTS.md`](AGENTS.md)) — it gives all auth header rules, read-only defaults, known Dacia Spring `403`/`404` responses, and CLI flags needed to get running immediately.

## Development & Tests

```bash
python3 -m py_compile src/dacia_api/*.py
python3 -m unittest discover -s tests -v
```

## Notes & Known Limits

- Write/control POST actions (`actions/hvac-start`, `kcm charge/start`, `ev/settings` writes) are **not yet verified** and are intentionally not exposed by default.
- On a GB Dacia Spring, `charge-mode`, `charging-settings`, `charge-schedule`, and `battery-inhibition-status` return `403`; `lock-status`, `pressure`, and `res-state` return `404`.
- All sample files in this repository are strictly synthetic; never commit real VINs, registration plates, GPS coordinates, passwords, tokens, or `~/.config/dacia-api/device.json`.

## License

MIT — see [`LICENSE`](LICENSE).
