# Endpoints (verified 2026-12-22, GB account, Dacia Spring)

All paths are on `https://api-wired-prod-1-euw1.wrd-aws.com` and need the
`apikey` + `x-gigya-id_token` headers (see auth.md).
`{acc}` = MYDACIA accountId, `{vin}` = vehicle VIN, country = `gb`.

## Working reads (200)

| path | notes |
| --- | --- |
| `GET /commerce/v1/persons/current?country=gb` | accounts list |
| `GET /commerce/v1/accounts/{acc}/vehicles?country=gb` | vehicleLinks (vin, brand, dealer, driver role) |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/details?country=gb` | model, engine, registration |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/contracts?country=gb&brand=DACIA&locale=en_GB&connectedServicesContracts=true&warranty=true&warrantyMaintenanceContracts=true` | 12 active contracts |
| `GET /commerce/v1/accounts/{acc}/vehicles/{vin}/alerts?country=gb` | `[]` when none |
| `GET /commerce/v1/accounts/{acc}/kamereon/kca/car-adapter/v1/cars/{vin}/cockpit` | `totalMileage`, `fuelQuantity`, `timestamp` |
| `GET .../kca/car-adapter/v2/cars/{vin}/battery-status` | `batteryLevel`, `batteryAutonomy`, `plugStatus`, `chargingStatus`, `chargingRemainingTime`, timestamps |
| `GET .../kca/car-adapter/v1/cars/{vin}/location` | `gpsLatitude`, `gpsLongitude`, `lastUpdateTime` |
| `GET .../kca/car-adapter/v1/cars/{vin}/hvac-status` | `hvacStatus`, `socThreshold` |
| `GET .../kca/car-adapter/v1/cars/{vin}/hvac-settings` | `mode`, `schedules` |
| `GET .../kca/car-adapter/v1/cars/{vin}/charges?start=YYYY-MM-DD&end=YYYY-MM-DD&country=gb` | charge sessions (`chargeStartDate`, levels, `chargeEnergyRecovered`, `chargeEndStatus`) |
| `GET /commerce/v1/accounts/{acc}/kamereon/kcm/v1/vehicles/{vin}/ev/settings?country=gb` | `chargeModeRq`, `chargeTimeStart`, `chargeDuration`, `preconditioningTemperature`, `programs[]` |
| `GET /commerce/v1/accounts/{acc}/kamereon/kcm/v1/vehicles/{vin}/ev/soc-levels?country=gb` | `socMin`, `socTarget` |

## Errors seen on this car

- `403 err.func.wired.forbidden`: `charge-mode`, `charging-settings`,
  `charge-schedule`, `battery-inhibition-status`, kcm `charge/settings`,
  kcm `charge/schedule`.
- `404 "There is no data for this vin and uid"`: `lock-status`, `pressure`,
  `res-state?country=gb`.
- `400` missing params: `alerts` / `recall-notifications` want `country`;
  `charges` wants `start` + `end` (LocalDate) and `country`; `contracts` wants
  `brand` + `locale`; `notification-settings` says "vehicle does not have a GDC
  gateway"; `kmr notifications` wants `notificationId`.
- `405`: `preferred-dealer` is not a GET; kcm `charge/start` is POST only.
- `virtual-keys` → `err.func.wired.get-vks`; `pnc/{vin}` → 404 no subscription.

## Not tested yet

POST actions: `v1/cars/{vin}/actions/{hvac-start,charge-mode,send-navigation}`,
`v2/cars/{vin}/actions/{charge-schedule,hvac-schedule}`, kcm `charge/start`
(POST), kcm `ev/settings` (write), `vehicles/{vin}/send-otp`, `valid-otp`,
`pop-init`, `valid-pop`, `validate-pairing`, `virtual-keys*`.

## Full path inventory

`data/endpoint_templates.txt` — 96 templates extracted from the APK dex
(pleroma: everything the app can call).
