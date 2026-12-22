# Endpoints (verified 2026-12-22, GB account, Dacia Spring)

All paths are served from `https://api-wired-prod-1-euw1.wrd-aws.com` and require both `apikey` and `x-gigya-id_token` headers (see [`auth.md`](auth.md)).

- `{acc}` = `MYDACIA` account ID
- `{vin}` = vehicle VIN
- `country` = ISO code (e.g. `gb`)

## Working Reads (`HTTP 200`)

| Path | Notes |
| --- | --- |
| `GET /commerce/v1/persons/current?country=gb` | Accounts list |
| `GET /commerce/v1/accounts/{acc}/vehicles?country=gb` | `vehicleLinks` (vin, brand, dealer, driver role) |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/details?country=gb` | Model, engine, registration |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/contracts?country=gb&brand=DACIA&locale=en_GB&connectedServicesContracts=true&warranty=true&warrantyMaintenanceContracts=true` | Active connected-services & warranty contracts |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/alerts?country=gb` | `[]` when no alerts are active |
| `GET /commerce/v1/accounts/{acc}/kamereon/kca/car-adapter/v1/cars/{vin}/cockpit` | `totalMileage`, `fuelQuantity`, `timestamp` |
| `GET .../kca/car-adapter/v2/cars/{vin}/battery-status` | `batteryLevel`, `batteryAutonomy`, `plugStatus`, `chargingStatus`, `chargingRemainingTime`, timestamps |
| `GET .../kca/car-adapter/v1/cars/{vin}/location` | `gpsLatitude`, `gpsLongitude`, `lastUpdateTime` |
| `GET .../kca/car-adapter/v1/cars/{vin}/hvac-status` | `hvacStatus`, `socThreshold` |
| `GET .../kca/car-adapter/v1/cars/{vin}/hvac-settings` | `mode`, `schedules` |
| `GET .../kca/car-adapter/v1/cars/{vin}/charges?start=YYYY-MM-DD&end=YYYY-MM-DD&country=gb` | Charge sessions (`chargeStartDate`, levels, `chargeEnergyRecovered`, `chargeEndStatus`) |
| `GET /commerce/v1/accounts/{acc}/kamereon/kcm/v1/vehicles/{vin}/ev/settings?country=gb` | `chargeModeRq`, `chargeTimeStart`, `chargeDuration`, `preconditioningTemperature`, `programs[]` |
| `GET /commerce/v1/accounts/{acc}/kamereon/kcm/v1/vehicles/{vin}/ev/soc-levels?country=gb` | `socMin`, `socTarget` |

## Errors Observed on Dacia Spring (GB)

- `403 err.func.wired.forbidden`: `charge-mode`, `charging-settings`, `charge-schedule`, `battery-inhibition-status`, kcm `charge/settings`, kcm `charge/schedule`.
- `404 "There is no data for this vin and uid"`: `lock-status`, `pressure`, `res-state?country=gb`.
- `400` missing params: `alerts` / `recall-notifications` require `country`; `charges` requires `start`, `end` (`YYYY-MM-DD`), and `country`; `contracts` requires `brand` and `locale`; `notification-settings` reports "vehicle does not have a GDC gateway"; `kmr notifications` requires `notificationId`.
- `405`: `preferred-dealer` is not a `GET`; kcm `charge/start` is `POST` only.
- `virtual-keys` returns `err.func.wired.get-vks`; `pnc/{vin}` returns `404` without a Plug & Charge subscription.

## Not Tested Yet

POST actions: `v1/cars/{vin}/actions/{hvac-start,charge-mode,send-navigation}`, `v2/cars/{vin}/actions/{charge-schedule,hvac-schedule}`, kcm `charge/start` (`POST`), kcm `ev/settings` (write), `vehicles/{vin}/send-otp`, `valid-otp`, `pop-init`, `valid-pop`, `validate-pairing`, and `virtual-keys*`.

## Full Path Inventory

See [`data/endpoint_templates.txt`](../data/endpoint_templates.txt) for the cleaned list of `/commerce/v1/...` path templates extracted from the mobile APK.
