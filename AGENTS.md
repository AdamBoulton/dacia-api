# AGENTS.md — AI Agent Notes

Unofficial documentation and zero-dependency Python CLI for the My Dacia (Renault Wired / Kamereon) API.

## Rules

- **Auth headers:** Run Gigya login -> `accounts.getJWT` -> send **both** `apikey` and `x-gigya-id_token: <JWT>`. Never send `Authorization: Bearer` (`401`). Omitting `apikey` returns `403`.
- **JWT caching:** JWTs live 15 minutes and are cached in `~/.config/dacia-api/device.json` (mode `0600`) together with remembered-device cookies (`gmid`/`ucid`). Reuse the cached JWT to avoid Gigya `403120` account lockouts.
- **Credentials & PII:** Read `DACIA_EMAIL` and `DACIA_PASSWORD` from the environment only. Never commit real VINs, registration plates, GPS coordinates, account IDs, tokens, or `device.json`.
- **Read-only by default:** Use `dacia-api state --json` or `dacia-api get <path>`. Write/POST commands are untested — always confirm with the user before sending any POST action.
- **Expected vehicle responses (Dacia Spring, GB):** `403` on `charge-mode`, `charging-settings`, `charge-schedule`, `battery-inhibition-status`; `404` on `lock-status`, `pressure`, `res-state`. The CLI handles per-endpoint errors gracefully in `state`.
- **Tests:** Run `python3 -m unittest discover -s tests -v` before opening PRs or pushing changes.
