#!/usr/bin/env python3
"""My Dacia (Renault Wired / Kamereon) API — zero-dependency CLI.

Unofficial. Reads vehicle state through the same endpoints the My Dacia app
uses. Standard library only (urllib).

Auth in one line: Gigya login (email + TFA once per device) -> accounts.getJWT
-> send the JWT in the *x-gigya-id_token* header together with `apikey`.

Environment:
    DACIA_EMAIL, DACIA_PASSWORD     required for login
    DACIA_GMID, DACIA_UCID         optional remembered-device ids
    DACIA_ACCOUNT, DACIA_VIN       optional (auto-discovered when omitted)
    DACIA_COUNTRY                  default: gb

Config cache: ~/.config/dacia-api/device.json (gmid/ucid + remembered
account/vin; never the password).
"""
from __future__ import annotations

import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

GIGYA_BASE = "https://gigya-prod-eu1.renaultgroup.com"
GIGYA_KEY = "4_wnKlaC2lVDIOYczsO3pJpg"
WIRED_BASE = "https://api-wired-prod-1-euw1.wrd-aws.com"
WIRED_APIKEY = "YjkKtHmGfaceeuExUDKGxrLZGGvtVS0J"

CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "dacia-api", "device.json"
)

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


def _load_config() -> dict:
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _save_config(cfg: dict) -> None:
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh)
    try:
        os.chmod(CONFIG_PATH, 0o600)
    except OSError:
        pass


def _gigya_call(opener, base, path, params, method="GET"):
    url = base + path
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    try:
        body = opener.open(urllib.request.Request(url, data=data), timeout=30).read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
    return json.loads(body.decode() or "{}")


def login(email: str, password: str, cfg: dict) -> str:
    """Return a Gigya login token, running the e-mail TFA challenge if asked."""
    host = GIGYA_BASE.split("//")[1]
    jar = http.cookiejar.CookieJar()
    for name in ("gmid", "ucid"):
        if cfg.get(name):
            jar.set_cookie(http.cookiejar.Cookie(
                0, name, cfg[name], None, False, host, True, False, "/", True,
                False, None, False, None, None, {}, False))
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]

    def raw_login():
        return _gigya_call(opener, GIGYA_BASE, "/accounts.login", {
            "apiKey": GIGYA_KEY, "loginID": email, "password": password,
            "format": "json"}, "POST")

    res = raw_login()
    if res.get("errorCode") == 403101:
        # First login on this device: e-mail TFA challenge.
        boot = _gigya_call(opener, GIGYA_BASE, "/accounts.webSdkBootstrap",
                           {"APIKey": GIGYA_KEY})
        del boot
        for c in jar:
            if c.name in ("gmid", "ucid"):
                cfg[c.name] = c.value
        reg = res["regToken"]
        init = _gigya_call(opener, GIGYA_BASE, "/accounts.tfa.initTFA", {
            "APIKey": GIGYA_KEY, "regToken": reg, "provider": "gigyaEmail",
            "mode": "verify", "gmid": cfg["gmid"], "ucid": cfg["ucid"]})
        assert init.get("errorCode") == 0, init
        ga = init["gigyaAssertion"]
        emails = _gigya_call(opener, GIGYA_BASE, "/accounts.tfa.email.getEmails",
                             {"APIKey": GIGYA_KEY, "gigyaAssertion": ga})
        email_id = emails["emails"][0]["id"]
        sent = _gigya_call(opener, GIGYA_BASE,
                           "/accounts.tfa.email.sendVerificationCode",
                           {"APIKey": GIGYA_KEY, "gigyaAssertion": ga,
                            "emailID": email_id})
        print(f"TFA code sent to {emails['emails'][0]['obfuscated']}")
        try:
            code = input("6-digit code: ").strip()
        except EOFError:
            raise SystemExit("no TFA code given (stdin closed) — re-run interactively")
        done = _gigya_call(opener, GIGYA_BASE,
                           "/accounts.tfa.email.completeVerification",
                           {"APIKey": GIGYA_KEY, "gigyaAssertion": ga,
                            "phvToken": sent["phvToken"], "code": code})
        assert done.get("errorCode") == 0, done
        fin = _gigya_call(opener, GIGYA_BASE, "/accounts.tfa.finalizeTFA", {
            "APIKey": GIGYA_KEY, "gigyaAssertion": ga,
            "providerAssertion": done["providerAssertion"], "regToken": reg,
            "tempDevice": "false"})
        assert fin.get("errorCode") == 0, fin
        res = raw_login()  # device now remembered (~30 days)
    if res.get("errorCode") != 0:
        raise SystemExit(f"login failed: {res.get('errorCode')} {res.get('errorMessage')}")
    return res["sessionInfo"]["cookieValue"]


def get_jwt(login_token: str) -> str:
    body = urllib.parse.urlencode({
        "ApiKey": GIGYA_KEY, "login_token": login_token,
        "fields": "data.personId,data.gigyaDataCenter", "expiration": 900,
    }).encode()
    req = urllib.request.Request(GIGYA_BASE + "/accounts.getJWT", data=body)
    out = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if not out.get("id_token"):
        raise SystemExit(f"getJWT failed: {out}")
    return out["id_token"]


def wired(path: str, jwt: str):
    req = urllib.request.Request(WIRED_BASE + path, headers={
        "apikey": WIRED_APIKEY, "x-gigya-id_token": jwt,
        "User-Agent": "okhttp/4.12.0", "Accept": "application/json"})
    try:
        return urllib.request.urlopen(req, timeout=30).read().decode()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code}: {exc.read().decode()[:300]}")


def discover(jwt: str, country: str) -> tuple:
    person = json.loads(wired(f"/commerce/v1/persons/current?country={country}", jwt))
    for acc in person.get("accounts", []):
        if acc.get("accountType") == "MYDACIA":
            vehicles = json.loads(wired(
                f"/commerce/v1/accounts/{acc['accountId']}/vehicles?country={country}", jwt))
            links = vehicles.get("vehicleLinks") or []
            if links:
                return acc["accountId"], links[0]["vin"]
    raise SystemExit("no MYDACIA vehicle found on this account")


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else "state"
    cfg = _load_config()
    country = os.environ.get("DACIA_COUNTRY", cfg.get("country", "gb"))
    if cmd == "login":
        token = login(os.environ["DACIA_EMAIL"], os.environ["DACIA_PASSWORD"], cfg)
        jwt = get_jwt(token)
        cfg["country"] = country
        if not cfg.get("accountId"):
            cfg["accountId"], cfg["vin"] = discover(jwt, country)
        _save_config(cfg)
        print(f"ok — account {cfg['accountId']} / {cfg['vin']}")
        return 0

    token = login(os.environ["DACIA_EMAIL"], os.environ["DACIA_PASSWORD"], cfg)
    jwt = get_jwt(token)
    if not cfg.get("vin"):
        cfg["accountId"], cfg["vin"] = discover(jwt, country)
        _save_config(cfg)
    acc, vin = cfg["accountId"], cfg["vin"]
    kca = f"/commerce/v1/accounts/{acc}/kamereon/kca/car-adapter/"
    kcm = f"/commerce/v1/accounts/{acc}/kamereon/kcm/v1/vehicles/{vin}/"

    if cmd == "state":
        import datetime
        end = datetime.date.today().isoformat()
        start = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
        for name, suffix in STATE_PATHS.items():
            path = suffix.format(vin=vin, country=country, start=start, end=end)
            try:
                body = wired(kca + path, jwt)
            except SystemExit as exc:
                print(f"{name}: {exc}")
                continue
            attrs = json.loads(body).get("data", {}).get("attributes", {})
            print(f"{name}: {json.dumps(attrs)[:400]}")
        for name, suffix in KCM_PATHS.items():
            print(f"{name}: {wired(kcm + suffix.format(country=country), jwt)[:400]}")
        return 0
    if cmd == "get":
        if len(argv) < 3:
            raise SystemExit("usage: dacia_api get <path>")
        print(wired(argv[2], jwt))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
