"""Unit tests for dacia_api CLI helpers (offline, zero network calls)."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dacia_api import cli


class DaciaApiTests(unittest.TestCase):
    def test_save_and_load_config_atomic_0600(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, "sub", "device.json")
            cli.save_config({"accountId": "acc-1", "vin": "UU1DBG00000000001"}, cfg_path)
            loaded = cli.load_config(cfg_path)
            self.assertEqual(loaded["accountId"], "acc-1")
            self.assertEqual(loaded["vin"], "UU1DBG00000000001")
            mode = stat.S_IMODE(os.stat(cfg_path).st_mode)
            self.assertEqual(mode, 0o600)

    def test_apply_env_overrides(self) -> None:
        base = {"country": "fr", "vin": "OLDVIN"}
        env = {
            "DACIA_GMID": "g123",
            "DACIA_UCID": "u456",
            "DACIA_ACCOUNT": "acc-9",
            "DACIA_VIN": "NEWVIN",
            "DACIA_COUNTRY": "gb",
        }
        out = cli.apply_env_overrides(base, env)
        self.assertEqual(out["gmid"], "g123")
        self.assertEqual(out["ucid"], "u456")
        self.assertEqual(out["accountId"], "acc-9")
        self.assertEqual(out["vin"], "NEWVIN")
        self.assertEqual(out["country"], "gb")

    def test_get_cached_jwt_respects_expiry_skew(self) -> None:
        now = time.time()
        self.assertEqual(
            cli.get_cached_jwt({"jwt": "tok-valid", "jwt_exp": now + 300}, now=now),
            "tok-valid",
        )
        self.assertIsNone(
            cli.get_cached_jwt({"jwt": "tok-expiring", "jwt_exp": now + 30}, now=now)
        )
        self.assertIsNone(cli.get_cached_jwt({}, now=now))

    def test_require_credentials_clean_error(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            cli.require_credentials({})
        self.assertIn("DACIA_EMAIL", str(ctx.exception))

    def test_fetch_state_isolates_kcm_and_state_errors(self) -> None:
        def fake_requester(path: str, _jwt: str) -> str:
            if "ev/settings" in path:
                raise SystemExit("HTTP 403: forbidden")
            if "ev/soc-levels" in path:
                return json.dumps({"socMin": 20, "socTarget": 80})
            if "cockpit" in path:
                return json.dumps({"data": {"attributes": {"totalMileage": 1234}}})
            return json.dumps({"data": {"attributes": {"ok": True}}})

        out = cli.fetch_state(
            "jwt-x", "acc-1", "UU1DBG00000000001", "gb", days=7, requester=fake_requester
        )
        self.assertEqual(out["cockpit"]["totalMileage"], 1234)
        self.assertIn("error", out["ev-settings"])
        self.assertEqual(out["ev-soc-levels"]["socTarget"], 80)

    def test_endpoint_templates_are_clean_paths(self) -> None:
        tpl_path = Path(__file__).resolve().parents[1] / "data" / "endpoint_templates.txt"
        lines = [line for line in tpl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreater(len(lines), 80)
        for line in lines:
            self.assertTrue(line.startswith("/commerce/v1/"), f"Unclean line: {line!r}")

    def test_synthetic_sample_exists_and_marked(self) -> None:
        sample_path = Path(__file__).resolve().parents[1] / "examples" / "state.sample.json"
        data = json.loads(sample_path.read_text(encoding="utf-8"))
        self.assertTrue(data["_meta"]["synthetic"])
        self.assertEqual(data["_meta"]["vin"], "UU1DBG00000000001")


if __name__ == "__main__":
    unittest.main()
