# Security Policy

## Reporting a Vulnerability

If you discover a security issue, credential leak, or PII exposure in this repository, please **do not** open a public issue. Use GitHub's private vulnerability reporting feature or contact the repository owner directly.

## Safe Usage

- Store credentials in environment variables (`DACIA_EMAIL`, `DACIA_PASSWORD`) rather than source files.
- Never commit `~/.config/dacia-api/device.json`, real VINs, registration plates, GPS coordinates, session cookies, or JWTs.
- Use `dacia-api logout` to clear the cached JWT when finished on shared machines.
