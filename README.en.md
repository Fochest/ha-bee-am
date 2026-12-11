# Home Assistant Custom Integration – BEAAM API

***English** • [Deutsch](README.md)*

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz)

This Home Assistant custom integration connects to the **internal Beaam API**. (https://developer.neoom.com/reference/concepts-terms-1)

It exposes measurements such as power production, consumption, grid import/export, battery state of charge, and **fraction values (e.g. PV → storage, PV → grid)** as Home Assistant sensors.

All sensors now also provide the `state_class` attribute so that they are evaluated correctly in Home Assistant dashboards.

> **Compatibility:** There is **no known minimum Beaam software version**. The integration only creates entities for datapoints your site actually reports — a missing one means a missing entity, not an error. Only **switching the charging mode** needs Beaam software that supports writing settings (introduced by NEOOM in **1.77**); without it you simply lose the select and the sensors keep working. Last verified against BEAAM API `2.13.0` (details and the checking tool: [`tools/README.md`](tools/README.md)).

---

## Installation

What changed in each version is listed in the [changelog](CHANGELOG.md).

### Via HACS (recommended)

The integration is available in the default [HACS](https://hacs.xyz) store, so there is no need to add a custom repository.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Fochest&repository=ha-bee-am&category=integration)

1. Open **HACS** in Home Assistant, search for `BEAAM Integration` and choose **Download** (or use the button above).
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add integration** and search for `Beaam`.

HACS will then notify you about updates.

### Manual

1. Download `beaam.zip` from the latest [release](https://github.com/Fochest/ha-bee-am/releases/latest) and extract it into:

   ```
   config/custom_components/beaam/
   ```

   so that the following structure exists:

   ```
   config/custom_components/beaam/__init__.py
   config/custom_components/beaam/manifest.json
   config/custom_components/beaam/sensor.py
   ...
   ```

2. Restart Home Assistant.

3. Go to **Settings → Devices & Services → Add integration** and search for `Beaam`.

---

## Configuration

How to create the **Bearer Token**:
- Log in at https://connect.neoom.com/users/sign_in with your Neoom credentials.
- Select the local site.
- In the menu under **Access management**, click **API keys**.
- Create a **key for the BEAAM API** and store it safely. This is the Bearer Token required in the next step.

During setup in the UI you need to provide:

- **Beaam IP/address** → e.g. `192.168.1.50`
- **Bearer Token** → API token for authentication

Sensors for all available data points are then created automatically.

---

## Supported endpoints

The integration uses the following REST endpoints of the Beaam API:

- `GET http://{beaamIp}/api/v1/site/state`  
  → returns current energy flows and KPIs
- `GET http://{beaamIp}/api/v1/site/configuration`  
  → returns site configuration data (used, among other things, for automatic discovery of wallboxes)
- `GET http://{beaamIp}/api/v1/things/{thingId}/states`  
  → returns the state of individual things (currently used for `CHARGING_POINT_AC`)
- `GET http://{beaamIp}/api/v1/things/{thingId}/settings`  
  → returns a thing's settings (including the charging mode `OPERATING_MODE_EMS`)
- `PUT http://{beaamIp}/api/v1/things/{thingId}/settings`  
  → writes settings (used to switch the wallbox charging mode)

---

## Sensors & units

The main sensors automatically receive **units**, **device classes**, and **state_class** so they are visualised correctly in Home Assistant:

| Key                             | Unit | Device Class | state_class |
|---------------------------------|------|--------------|-------------|
| POWER_PRODUCTION                | W    | power        | measurement |
| POWER_CONSUMPTION                | W    | power        | measurement |
| POWER_CONSUMPTION_CALC          | W    | power        | measurement |
| POWER_APPLIANCES                | W    | power        | measurement |
| POWER_CHARGING_STATIONS         | W    | power        | measurement |
| POWER_HEATING                   | W    | power        | measurement |
| POWER_GRID                      | W    | power        | measurement |
| POWER_GRID_REMAINING            | W    | power        | measurement |
| POWER_STORAGE                   | W    | power        | measurement |
| MAX_NETWORK_UTILIZATION         | W    | power        | measurement |
| ENERGY_PRODUCED                 | Wh   | energy       | total_increasing |
| ENERGY_CONSUMED                 | Wh   | energy       | total_increasing |
| ENERGY_CONSUMED_CALC            | Wh   | energy       | total_increasing |
| ENERGY_APPLIANCES               | Wh   | energy       | total_increasing |
| ENERGY_CHARGING_STATIONS        | Wh   | energy       | total_increasing |
| ENERGY_HEATING                  | Wh   | energy       | total_increasing |
| ENERGY_IMPORTED                 | Wh   | energy       | total_increasing |
| ENERGY_EXPORTED                 | Wh   | energy       | total_increasing |
| ENERGY_CHARGED                  | Wh   | energy       | total_increasing |
| ENERGY_DISCHARGED               | Wh   | energy       | total_increasing |
| STATE_OF_CHARGE                 | %    | battery      | measurement |
| SELF_SUFFICIENCY                | %    | –            | measurement |
| FRACTION_PV_TO_STORAGE          | %    | –            | measurement |
| FRACTION_PV_TO_GRID             | %    | –            | measurement |
| FRACTION_PV_TO_CONSUMPTION      | %    | –            | measurement |
| FRACTION_GRID_TO_STORAGE        | %    | –            | measurement |
| FRACTION_GRID_TO_CONSUMPTION    | %    | –            | measurement |
| FRACTION_STORAGE_TO_CONSUMPTION | %    | –            | measurement |
| FRACTION_STORAGE_TO_GRID        | %    | –            | measurement |

All **fraction values** are automatically converted from decimals (e.g. `0.1188`) into percent (e.g. `11.88 %`).

Notes on consumption:

- `POWER_CONSUMPTION_CALC` / `ENERGY_CONSUMED_CALC` are the **calculated total consumption** for sites without a dedicated consumption meter. With a meter installed NEOOM sends `POWER_CONSUMPTION` / `ENERGY_CONSUMED` (measured) instead. Use these for whole-home consumption.
- `POWER_APPLIANCES` is, per NEOOM, a **residual**: total consumption minus all other sub-consumers (`POWER_CHARGING_STATIONS`, `POWER_HEATING`, …). Do *not* use it as total consumption.
- Keys not explicitly mapped are given W/Wh automatically based on their `POWER_*`/`ENERGY_*` prefix. Keys without a known prefix (e.g. plain status strings) are created **disabled by default** so they don't clutter the activity stream — enable them manually in Home Assistant if needed.
- `POWER_GRID_REMAINING` is the power headroom left at the grid connection. The corresponding limits come from `/site/configuration` under `siteInfo.gridConnections` (`maxPowerSupply` / `maxPowerFeedIn`). Sites for which NEOOM does not compute the value report `null`, leaving the sensor "unknown".

---

## Reachability (binary sensors)

For each device category NEOOM publishes a **BOOLEAN flag** in `energyFlow` indicating whether the Beaam currently reaches the things of that class. These keys are created as `binary_sensor` entities with `device_class: connectivity` (and therefore *no longer* as plain sensors):

| Key                     | Meaning                        |
|-------------------------|--------------------------------|
| PRODUCERS_ONLINE        | producers (PV) reachable        |
| STORAGES_ONLINE         | storage/battery reachable       |
| GRID_METERS_ONLINE      | grid meters reachable           |
| CHARGING_POINTS_ONLINE  | charging points reachable       |
| HEATING_ONLINE          | heating reachable               |

In addition, every wallbox gets a `binary_sensor` from its **`CONNECTION`** state — whether the Beaam reaches the station itself.

Notes:

- If a category does not exist in the site (e.g. no heating), NEOOM reports `null`. The binary sensor deliberately stays **"unknown"** instead of being flattened to "disconnected", which would make an absent category look like a fault.
- `CHARGING_POINTS_ONLINE` and `CONNECTION` are independent of `CP_STATE_CODE`: a station can be reachable (`true`) while reporting itself as `UNAVAILABLE`. Use the connectivity flag for outage alerts and `CP_STATE_CODE` for charging state.
- **Upgrading from ≤ 0.5.0:** the `*_ONLINE` keys used to be created as (disabled-by-default) plain sensors. After the update they appear as binary sensors; the old disabled `sensor.*` entries remain as registry leftovers and can be deleted.

---

## Wallbox (CHARGING_POINT_AC)

Every wallbox of type `CHARGING_POINT_AC` configured on the site is detected automatically (discovery via `/site/configuration` based on the thing type — the actual thing ID is not hard-coded) and added as its own device in Home Assistant. For each wallbox, the following sensors are created:

| Key                       | Unit | Device Class | state_class      |
|---------------------------|------|--------------|------------------|
| ACTIVE_POWER              | W    | power        | measurement      |
| MAX_POWER_CHARGE          | W    | power        | measurement      |
| MAX_POWER_CHARGE_FALLBACK | W    | power        | measurement      |
| CURRENT_P1 / P2 / P3      | A    | current      | measurement      |
| VOLTAGE_P1 / P2 / P3      | V    | voltage      | measurement      |
| CONSUMED_ENERGY_TOTAL     | Wh   | energy       | total_increasing |
| CONSUMED_ENERGY_ACTUAL    | Wh   | energy       | total            |
| CHARGING_PROCESS_ENERGY   | Wh   | energy       | total            |
| CHARGING_TIME             | s    | duration     | measurement      |
| EV_STATE_CODE             | –    | –            | –                |
| CP_STATE_CODE             | –    | –            | –                |
| PHASE_SWITCHING_MODE      | –    | –            | –                |
| LAST_RFID_CARD            | –    | –            | –                |
| SERIAL_NUMBER             | –    | –            | –                |
| FIRMWARE_VERSION          | –    | –            | –                |
| ERROR_CODES               | –    | –            | – (diagnostic)   |

Notes:

- `CONSUMED_ENERGY_TOTAL` is the cumulative lifetime counter of the wallbox and is suitable for the Home Assistant Energy Dashboard.
- `ERROR_CODES` is delivered as a string array. Because a Home Assistant state must be scalar, multiple codes are joined with commas and an empty list is reported as **`OK`**. The entity is categorised as **diagnostic**.
- `SERIAL_NUMBER` and `FIRMWARE_VERSION` may stay empty if the Beaam never received them from the station — even when `CONNECTION` reports `true`.
- `CONSUMED_ENERGY_ACTUAL` and `CHARGING_PROCESS_ENERGY` refer to the **current charging session** and are therefore classified as `total` (not `total_increasing`), as they reset with every new session.
- Multiple wallboxes are queried in parallel; the failure of a single wallbox does not prevent the remaining sensors from updating.

### Live charging status

On top of the raw values, every wallbox gets four derived sensors that make the charging process readable:

| Sensor | Content |
|---|---|
| **Ladestatus** (charging status) | One state instead of raw codes: available, waiting for solar surplus, connected (not charging), charging (solar), charging (fast), charging, error, offline, unknown |
| **Ladevorgang Energie** (session energy) | Energy of the current or last charging process in kWh (from `CHARGING_PROCESS_ENERGY`) |
| **Ladedauer** (session duration) | Duration of the charging process, shown in minutes (from `CHARGING_TIME`) |
| **Ladephasen** (phases) | Number of phases currently carrying current (0–3, from 1 A per phase) |

The charging status also carries the attributes `power_kw`, `session_energy_kwh`, `session_duration` (h:mm), `phases`, `charging_mode` and the raw codes `cp_state_code` and `ev_state_code` — handy for a dashboard card.

How the charging status is determined:

- If the Beaam reports `CONNECTION = false`, it is **offline**; if the wallbox reports error codes, **error**.
- From 100 W of charging power the wallbox counts as charging; the charging mode tells **charging (solar)** from **charging (fast)**.
- Without power, `EV_STATE_CODE` decides: no vehicle → **available**; vehicle connected → **waiting for solar surplus** in solar mode, otherwise **connected, not charging** (car full or paused).
- `CP_STATE_CODE` describes the wallbox's availability as charging apps show it: `AVAILABLE` = free, `CHARGING` = charging, `UNAVAILABLE` = **not free for a new vehicle**, the connected car is not charging right now. That can be a solar pause (the Beaam paused charging, for example because the battery has priority) or a finished charging process with the station waiting for the cable to be unplugged. The charging status uses it only as a fallback, because vehicle state and power are more precise.
- After a finished charging process, later solar surplus does not start a new one. So if the status shows **waiting for solar surplus** for a long time although there is enough surplus: unplug, wait longer than the wallbox's disconnect timeout (Compleo: 30 s) and plug in again.
- NEOOM does not document the possible values of `CP_STATE_CODE` and `EV_STATE_CODE`; the mapping is based on observation, unknown values yield **unknown** instead of a wrong state.

### Switch charging mode (select)

For every wallbox that exposes the `OPERATING_MODE_EMS` setting, a **`select` entity "Lademodus" (charging mode)** is created as well. It lets you switch the charging mode straight from Home Assistant (writes via `PUT /things/{thingId}/settings`):

| Option      | `OPERATING_MODE_EMS` | offered |
|-------------|----------------------|---------|
| Solar       | `EXCESS_CONSUMPTION` | yes     |
| Schnell     | `FAST_CHARGING`      | yes     |
| Intelligent | `GRIID_CONTROLLED`   | no      |
| Ausgenommen | `DEVICE_CONTROLLED`  | no      |
| Flexibilitätsvermarktung | `FLEXIBILITY_MARKETING` | no |

- **Solar** charges from PV surplus, **Schnell** (fast) at full power. Both are always selectable.
- **Intelligent** leaves it to neoom CONNECT Ai to decide when charging is cheapest and **requires a CONNECT Mega or Giga subscription**. Whether one exists **cannot** be determined through the local API — there is no entitlement field, and a Beaam without the subscription accepts and keeps the value anyway (measured: `200`, held for five minutes, no server-side rollback). So there is nothing to react to, and what such a station does is unknown — the plausible failure is that no charging plan ever arrives and the car silently does not charge. The mode is therefore **not offered as a choice**: with the subscription you set it once in the neoom app, after which the wallbox reports it and it becomes selectable here. Switching away from it is a one-way door, which is exactly right if the subscription has lapsed.
- **Ausgenommen** would take the wallbox out of CONNECT's control entirely and **Flexibilitätsvermarktung** is not a charging mode, so both are labelled only, never offered.
- While the wallbox actually reports one of those modes it stays in the list so the current state is representable. An **unknown** value appears as a raw option.
- The parameters for "Intelligent" — charging amount and departure time — exist as the settings `GRIID_CHARGING_ENERGY` and `GRIID_EV_DEPARTURE_TIME` and are not exposed yet.
- After switching, the coordinator refreshes immediately so the new mode appears without waiting for the polling interval.

NEOOM does not document the permitted values anywhere in the API (`SettingDto.value` is merely `string|number|boolean`); the table above comes from the CONNECT portal's translations under the key `OPERATING_MODE_EMS/values`.

---

## Notes

- The integration works **locally** against the Beaam's internal API — no cloud connection required.
- Polling interval: **30 seconds** by default (configured in the `DataUpdateCoordinator`).
- For debugging in the Home Assistant log, you can enable the logger:

  ```yaml
  logger:
    default: info
    logs:
      custom_components.beaam: debug
  ```

---

## ToDo / future extensions

- Further write actions via `POST /things/{thingId}/commands` (e.g. charging power, start/stop). Note: per NEOOM, commands only apply to datapoints marked `"controllable": true` in `/site/configuration`. On a `CHARGING_POINT_AC` that may be limited to `MAX_POWER_CHARGE`, `MAX_POWER_CHARGE_FALLBACK` and `PHASE_SWITCHING_MODE` — commands such as `STATION_AVAILABILITY` or `ENABLE_CHARGING` exist in the API enum but are not necessarily available on your own thing.
- Support for additional thing types (BATTERY, PV, INVERTER, ELECTRICITY_METER_AC) analogous to the wallbox integration. `BATTERY` exposes `OPERATING_MODE_EMS` as well, so the charging-mode select would apply to the storage unchanged.
- `GRIID_CHARGING_ENERGY` and `GRIID_EV_DEPARTURE_TIME` as number and datetime entities, so the "Intelligent" mode can be parameterised
- Configurable polling interval

---

## License

MIT

## Disclaimer

**Unofficial project.** This integration is not an official NEOOM project. It is not developed, reviewed, supported or endorsed by NEOOM, and I have no connection to NEOOM. NEOOM, Beaam, Compleo and any other names and trademarks mentioned belong to their respective owners and are used here only to describe compatibility. This is a purely private development project without commercial intent.

**Use at your own risk.** The integration talks to the local Beaam API and can write to it, for example switching a wallbox's charging mode. I accept no liability for damage to hardware (Beaam, wallbox, inverter, storage, vehicle, house installation and anything connected to them), for malfunctions, data loss, lost savings or higher energy costs. To the extent permitted by law, this also covers indirect damages.

**No warranty.** The software is provided as is (see the MIT license), without any guarantee of function, fitness or freedom from errors. NEOOM does not promise the local API as a stable interface for third parties; changes to the Beaam software or API can break the integration or cause unexpected behavior at any time. The integration is not intended for safety-critical control.

**Manufacturer and support.** I cannot judge whether using this integration affects warranty or support claims toward NEOOM or other manufacturers. Please do not send questions or bug reports about this integration to NEOOM; use this repository instead.
