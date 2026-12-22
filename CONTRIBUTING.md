# Contributing

Contributions that improve documentation accuracy, add safe read-only features, or expand test coverage are welcome.

## Guidelines

1. **Zero runtime dependencies:** Keep `src/dacia_api/` strictly Python standard library (`>=3.10`).
2. **Never commit secrets or PII:** Do not include real VINs, registration plates, GPS coordinates, account IDs, passwords, cookies, or JWTs in code, examples, tests, or issues.
3. **Run checks locally before opening a PR:**
   ```bash
   python3 -m py_compile src/dacia_api/*.py
   python3 -m unittest discover -s tests -v
   ```
4. **Keep write/POST actions opt-in and clearly documented.**
