#!/usr/bin/env python3
"""My Dacia (Renault Wired / Kamereon) API — zero-dependency CLI.

Unofficial. Reads vehicle state through the same endpoints the My Dacia app
uses. Standard library only (urllib).

Auth in one line: Gigya login (email + TFA once per device) -> accounts.getJWT
-> send the JWT in the `x-gigya-id_token` header together with `apikey`.

Environment:
    DACIA_EMAIL, DACIA_PASSWORD     required when no valid cached JWT exists
    DACIA_GMID, DACIA_UCID          optional remembered-device cookies
    DACIA_ACCOUNT, DACIA_VIN        optional (auto-discovered when omitted)
    DACIA_COUNTRY                   default: gb

Config cache: ~/.config/dacia-api/device.json (gmid/ucid, short-lived cached
JWT, and remembered account/vin; never stores your password).
"""
from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

GIGYA_BASE = "https://gigya-prod-eu1.renaultgroup.com"
GIGYA_KEY = "4_wnKlaC2lVDIOYczsO3pJpg"
WIRED_BASE = "https://api-wired-prod-1-euw1.wrd-aws.com"
WIRED_APIKEY = "YjkKtHmGfaceeuExUDKGxrLZGGvtVS0J"

DEFAULT_CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "dacia-api", "device.json"
)
JWT_SKEW_SECONDS = 60

STATE_PATHS = {
    "cockpit": "v1/cars/{vin}/cockpit",
    "battery-status": "v2/cars/{vin}/battery-status",
    "location": "v1/cars/{vin}/location",
    "hvac-status": "v1/cars/{vin}/hvac-status",
    "hvac-settings": "v1/cars/{vin}/hvac-settings",
    "charges": "v1/cars/{vin}/charges?start={start}&end={end}&country={country}",
}
KCM_PATHS = {
    "ev-settings": "ev/settings?country={country}",
    "ev-soc-levels": "ev/soc-levels?country={country}",
}


def load_config(path: str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load cached device configuration JSON (returns empty dict if absent)."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict[str, Any], path: str = DEFAULT_CONFIG_PATH) -> None:
    """Atomically write cached config with 0o600 permissions from creation."""
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    tmp_path = f"{path}.tmp.{os.getpid()}"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    fd = os.open(tmp_path, flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def apply_env_overrides(cfg: dict[str, Any], env: dict[str, str] | None = None) -> dict[str, Any]:
    """Apply optional environment variable overrides onto the loaded config."""
    source = env if env is not None else os.environ
    mapping = {
        "DACIA_GMID": "gmid",
        "DACIA_UCID": "ucid",
        "DACIA_ACCOUNT": "accountId",
        "DACIA_VIN": "vin",
        "DACIA_COUNTRY": "country",
    }
    out = dict(cfg)
    for env_key, cfg_key in mapping.items():
        val = source.get(env_key, "").strip()
        if val:
            out[cfg_key] = val
    out.setdefault("country", "gb")
    return out


def get_cached_jwt(cfg: dict[str, Any], now: float | None = None) -> str | None:
    """Return a cached JWT if it still has more than JWT_SKEW_SECONDS left."""
    ts = now if now is not None else time.time()
    token = cfg.get("jwt")
    exp = cfg.get("jwt_exp", 0)
    if isinstance(token, str) and token and isinstance(exp, (int, float)):
        if exp - ts > JWT_SKEW_SECONDS:
            return token
    return None


def _gigya_call(
    opener: urllib.request.OpenerDirector,
    base: str,
    path: str,
    params: dict[str, Any],
    method: str = "GET",
) -> dict[str, Any]:
    url = base + path
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode("utf-8")
    try:
        body = opener.open(urllib.request.Request(url, data=data), timeout=30).read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
    return json.loads(body.decode("utf-8") or "{}")


def require_credentials(env: dict[str, str] | None = None) -> tuple[str, str]:
    """Fetch DACIA_EMAIL and DACIA_PASSWORD with a clean error if missing."""
    source = env if env is not None else os.environ
    email = source.get("DACIA_EMAIL", "").strip()
    password = source.get("DACIA_PASSWORD", "")
    if not email or not password:
        raise SystemExit(
            "Missing credentials: set DACIA_EMAIL and DACIA_PASSWORD environment variables."
        )
    return email, password


def login(
    email: str,
    password: str,
    cfg: dict[str, Any],
    input_fn: Callable[[str], str] = input,
) -> str:
    """Return a Gigya login token, running the e-mail TFA challenge if asked."""
    host = GIGYA_BASE.split("//")[1]
    jar = http.cookiejar.CookieJar()
    for name in ("gmid", "ucid"):
        if cfg.get(name):
            jar.set_cookie(
                http.cookiejar.Cookie(
                    0, name, cfg[name], None, False, host, True, False, "/", True,
                    False, None, False, None, None, {}, False,
                )
            )
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]

    def raw_login() -> dict[str, Any]:
        return _gigya_call(
            opener,
            GIGYA_BASE,
            "/accounts.login",
            {"apiKey": GIGYA_KEY, "loginID": email, "password": password, "format": "json"},
            "POST",
        )

    res = raw_login()
    if res.get("errorCode") == 403101:
        _gigya_call(opener, GIGYA_BASE, "/accounts.webSdkBootstrap", {"APIKey": GIGYA_KEY})
        for cookie in jar:
            if cookie.name in ("gmid", "ucid"):
                cfg[cookie.name] = cookie.value
        if not cfg.get("gmid") or not cfg.get("ucid"):
            raise SystemExit(
                "Gigya bootstrap did not return gmid/ucid device cookies. "
                "Provide DACIA_GMID and DACIA_UCID or retry."
            )
        reg = res.get("regToken", "")
        init = _gigya_call(
            opener,
            GIGYA_BASE,
            "/accounts.tfa.initTFA",
            {
                "APIKey": GIGYA_KEY,
                "regToken": reg,
                "provider": "gigyaEmail",
                "mode": "verify",
                "gmid": cfg["gmid"],
                "ucid": cfg["ucid"],
            },
        )
        if init.get("errorCode") != 0:
            raise SystemExit(f"TFA init failed: {init.get('errorCode')} {init.get('errorMessage')}")
        ga = init["gigyaAssertion"]
        emails = _gigya_call(
            opener, GIGYA_BASE, "/accounts.tfa.email.getEmails",
            {"APIKey": GIGYA_KEY, "gigyaAssertion": ga},
        )
        email_id = emails["emails"][0]["id"]
        sent = _gigya_call(
            opener, GIGYA_BASE, "/accounts.tfa.email.sendVerificationCode",
            {"APIKey": GIGYA_KEY, "gigyaAssertion": ga, "emailID": email_id},
        )
        print(f"TFA code sent to {emails['emails'][0]['obfuscated']}", file=sys.stderr)
        try:
            code = input_fn("6-digit code: ").strip()
        except EOFError:
            raise SystemExit("No TFA code given (stdin closed); re-run interactively.")
        done = _gigya_call(
            opener,
            GIGYA_BASE,
            "/accounts.tfa.email.completeVerification",
            {"APIKey": GIGYA_KEY, "gigyaAssertion": ga, "phvToken": sent["phvToken"], "code": code},
        )
        if done.get("errorCode") != 0:
            raise SystemExit(f"TFA verification failed: {done.get('errorCode')} {done.get('errorMessage')}")
        fin = _gigya_call(
            opener,
            GIGYA_BASE,
            "/accounts.tfa.finalizeTFA",
            {
                "APIKey": GIGYA_KEY,
                "gigyaAssertion": ga,
                "providerAssertion": done["providerAssertion"],
                "regToken": reg,
                "tempDevice": "false",
            },
        )
        if fin.get("errorCode") != 0:
            raise SystemExit(f"TFA finalize failed: {fin.get('errorCode')} {fin.get('errorMessage')}")
        res = raw_login()

    if res.get("errorCode") != 0:
        raise SystemExit(f"Login failed: {res.get('errorCode')} {res.get('errorMessage')}")
    return res["sessionInfo"]["cookieValue"]


def get_jwt(login_token: str, expiration: int = 900) -> tuple[str, int]:
    """Exchange a Gigya session token for a short-lived JWT and expiry epoch."""
    body = urllib.parse.urlencode({
        "ApiKey": GIGYA_KEY,
        "login_token": login_token,
        "fields": "data.personId,data.gigyaDataCenter",
        "expiration": expiration,
    }).encode("utf-8")
    req = urllib.request.Request(GIGYA_BASE + "/accounts.getJWT", data=body)
    out = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
    if not out.get("id_token"):
        raise SystemExit(f"getJWT failed: {out.get('errorCode')} {out.get('errorMessage')}")
    return out["id_token"], int(time.time()) + expiration


def wired(path: str, jwt: str) -> str:
    """Perform an authenticated GET request against the Renault Wired / Kamereon API."""
    req = urllib.request.Request(
        WIRED_BASE + path,
        headers={
            "apikey": WIRED_APIKEY,
            "x-gigya-id_token": jwt,
            "User-Agent": "okhttp/4.12.0",
            "Accept": "application/json",
        },
    )
    try:
        return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise SystemExit(f"HTTP {exc.code}: {detail}")


def discover(jwt: str, country: str) -> tuple[str, str]:
    """Auto-discover the first MYDACIA accountId and vehicle VIN."""
    person = json.loads(wired(f"/commerce/v1/persons/current?country={country}", jwt))
    for acc in person.get("accounts", []):
        if acc.get("accountType") == "MYDACIA":
            vehicles = json.loads(
                wired(f"/commerce/v1/accounts/{acc['accountId']}/vehicles?country={country}", jwt)
            )
            links = vehicles.get("vehicleLinks") or []
            if links:
                return acc["accountId"], links[0]["vin"]
    raise SystemExit("No MYDACIA vehicle found on this account.")


def obtain_jwt(cfg: dict[str, Any], force_login: bool = False) -> str:
    """Use cached JWT if valid, otherwise login and refresh the cache."""
    if not force_login:
        cached = get_cached_jwt(cfg)
        if cached:
            return cached
    email, password = require_credentials()
    token = login(email, password, cfg)
    jwt, exp = get_jwt(token)
    cfg["jwt"] = jwt
    cfg["jwt_exp"] = exp
    save_config(cfg)
    return jwt


def fetch_state(
    jwt: str,
    account_id: str,
    vin: str,
    country: str,
    days: int = 7,
    requester: Callable[[str, str], str] = wired,
) -> dict[str, Any]:
    """Fetch all proven read-only telemetry endpoints without aborting on per-endpoint errors."""
    end = datetime.date.today().isoformat()
    start = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    kca = f"/commerce/v1/accounts/{account_id}/kamereon/kca/car-adapter/"
    kcm = f"/commerce/v1/accounts/{account_id}/kamereon/kcm/v1/vehicles/{vin}/"
    result: dict[str, Any] = {}

    for name, suffix in STATE_PATHS.items():
        path = kca + suffix.format(vin=vin, country=country, start=start, end=end)
        try:
            payload = json.loads(requester(path, jwt))
            result[name] = payload.get("data", {}).get("attributes", payload)
        except SystemExit as exc:
            result[name] = {"error": str(exc)}

    for name, suffix in KCM_PATHS.items():
        path = kcm + suffix.format(country=country)
        try:
            result[name] = json.loads(requester(path, jwt))
        except SystemExit as exc:
            result[name] = {"error": str(exc)}

    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dacia-api",
        description="Unofficial zero-dependency CLI for the My Dacia / Renault Wired (Kamereon) API.",
    )
    sub = parser.add_subparsers(dest="command")

    p_login = sub.add_parser("login", help="Authenticate via Gigya (runs e-mail TFA once per device).")
    p_login.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_state = sub.add_parser("state", help="Read vehicle telemetry summary (read-only).")
    p_state.add_argument("--json", action="store_true", help="Emit full structured JSON output.")
    p_state.add_argument("--days", type=int, default=7, help="Charge history lookback days (default: 7).")

    p_get = sub.add_parser("get", help="Send an authenticated GET request to any /commerce/v1/... path.")
    p_get.add_argument("path", help="API path starting with /commerce/v1/...")

    sub.add_parser("logout", help="Clear cached JWT while keeping remembered device cookies.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    cmd = args.command or "state"

    cfg = apply_env_overrides(load_config())
    country = cfg.get("country", "gb")

    if cmd == "logout":
        cfg.pop("jwt", None)
        cfg.pop("jwt_exp", None)
        save_config(cfg)
        print("Cleared cached JWT.")
        return 0

    if cmd == "login":
        jwt = obtain_jwt(cfg, force_login=True)
        if not cfg.get("accountId") or not cfg.get("vin"):
            cfg["accountId"], cfg["vin"] = discover(jwt, country)
        save_config(cfg)
        if getattr(args, "json", False):
            print(json.dumps({"ok": True, "accountId": cfg["accountId"], "vin": cfg["vin"], "country": country}))
        else:
            print(f"ok - account {cfg['accountId']} / {cfg['vin']}")
        return 0

    jwt = obtain_jwt(cfg)
    if not cfg.get("accountId") or not cfg.get("vin"):
        cfg["accountId"], cfg["vin"] = discover(jwt, country)
        save_config(cfg)

    if cmd == "state":
        days = getattr(args, "days", 7)
        data = fetch_state(jwt, cfg["accountId"], cfg["vin"], country, days=days)
        if getattr(args, "json", False):
            print(json.dumps(data, indent=2))
        else:
            for name, val in data.items():
                print(f"{name}: {json.dumps(val)[:400]}")
        return 0

    if cmd == "get":
        print(wired(args.path, jwt))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
