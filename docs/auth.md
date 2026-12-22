# Authentication

Everything here is from the app's own login flow (Gigya / ID Connect). No
probing, just the same calls the app makes.

## 1. Gigya login

`POST https://gigya-prod-eu1.renaultgroup.com/accounts.login`
(form-encoded)

| field | value |
| --- | --- |
| apiKey | `4_wnKlaC2lVDIOYczsO3pJpg` |
| loginID | account e-mail |
| password | account password |
| format | `json` |

- Success → `errorCode: 0`, `sessionInfo.cookieValue` = **login_token** (also
  the `gac_<apiKey>` cookie).
- `403042` = wrong e-mail/password (same code for unknown user and wrong password).
- `403120` = temporarily locked after ~5 bad attempts (clears in ~5–6 min).
- `403101` = **Account Pending TFA Verification**, includes `regToken` →
  go to step 2.

## 2. E-mail TFA (one time per device)

First call `GET accounts.webSdkBootstrap?APIKey=<key>` and keep the
`gmid` and `ucid` **cookies** (they identify the device; without them
initTFA answers `409038 Missing DeviceId`).

Then, all `GET` on the same host:

1. `accounts.tfa.initTFA?APIKey&regToken&provider=gigyaEmail&mode=verify&gmid&ucid`
   → `gigyaAssertion`
2. `accounts.tfa.email.getEmails?APIKey&gigyaAssertion` → `emails[0].id`
3. `accounts.tfa.email.sendVerificationCode?APIKey&gigyaAssertion&emailID`
   → code arrives by e-mail, response has `phvToken`
4. `accounts.tfa.email.completeVerification?APIKey&gigyaAssertion&phvToken&code`
   → `providerAssertion`
5. `accounts.tfa.finalizeTFA?APIKey&gigyaAssertion&providerAssertion&regToken&tempDevice=false`
   → device remembered (~30 days)
6. Call `accounts.login` again → `errorCode: 0`.

Later logins: send `gmid` and `ucid` as cookies; no TFA prompt.

## 3. JWT

`POST accounts.getJWT` (form): `ApiKey`, `login_token` (the cookie value from
step 1), `fields=data.personId,data.gigyaDataCenter`, `expiration=900`
→ `id_token` (Gigya JWT, valid 15 min).

The CLI caches this JWT (with `jwt_exp`) atomically in
`~/.config/dacia-api/device.json` (mode `0600`) and refreshes it automatically
within 60 seconds of expiry to avoid repeated logins and `403120` lockouts.
Use `dacia-api logout` to clear the cached JWT while keeping device cookies.

## 4. Calling the vehicle API

Base: `https://api-wired-prod-1-euw1.wrd-aws.com`

```
GET /commerce/v1/... HTTP/1.1
apikey: YjkKtHmGfaceeuExUDKGxrLZGGvtVS0J
x-gigya-id_token: <JWT>
User-Agent: okhttp/4.12.0
```

- Works only with **both** headers. `x-gigya-id_token` alone (no `apikey`) → 403.
  Adding `Authorization: Bearer <JWT>` as well → 401. So: no Bearer header.
- `Authorization: Bearer <JWT>` alone → `401 err.func.wired.unauthorized`.

## IDs

`GET /commerce/v1/persons/current?country=gb` → `accounts[]`
(`accountType` `MYDACIA` is the one with vehicles) →
`GET /commerce/v1/accounts/{accountId}/vehicles?country=gb` → `vehicleLinks[]`.

## App OIDC (not needed, for reference)

The app itself uses OIDC: issuer
`https://gigya-prod-eu1.idconnect.renaultgroup.com/oidc/op/v1.0/3_VgdkgtIRH3AdHvJm-cjV2ug2EFE0lxt0IJzMC4MFqZjFpn_GYFXVdNZ19L7wZX0N`,
client_id `qiXX6GdXSgerKxYqvdAblK_M`, redirect `mydacia://login_callback`,
PKCE S256 + client secret. The legacy Gigya JWT above is accepted, so the
OIDC dance is unnecessary for our purposes.
