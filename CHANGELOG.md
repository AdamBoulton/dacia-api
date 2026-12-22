# Changelog

All notable changes to this project are documented here.

## [1.0.0] - 2026-12-22

### Added
- Installable zero-dependency Python package (`src/dacia_api/`) with `dacia-api` console script (`pyproject.toml`).
- Atomic `0o600` config persistence (`device.json`) and 15-minute JWT caching with `dacia-api logout`.
- Support for documented env overrides (`DACIA_GMID`, `DACIA_UCID`, `DACIA_ACCOUNT`, `DACIA_VIN`, `DACIA_COUNTRY`).
- Structured `--json` and `--days` options on `dacia-api state`.
- Per-endpoint error isolation across both `STATE_PATHS` and `KCM_PATHS`.
- Unit test suite (`tests/test_dacia_api.py`), GitHub Actions CI + PII/secret scan, community templates, and hero artwork (`assets/`).
- Synthetic example snapshot (`examples/state.sample.json`).

### Changed
- Removed personal vehicle snapshot (`data/state_snapshot_2026-12-22.json`) and scrubbed all real identifiers from repository history.
- Cleaned raw DEX string-length prefix bytes from `data/endpoint_templates.txt`.
- Expanded `README.md`, `docs/endpoints.md`, and `AGENTS.md`.
