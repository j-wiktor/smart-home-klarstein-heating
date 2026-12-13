# IoT Smart Heating Control System 🌡️💻

A multi-room electric heating and energy-monitoring project built around Home Assistant, Python (Pyscript), local Shelly control and time-series telemetry. The goal is to improve thermal comfort and energy efficiency while developing practical Data Engineering skills in a real-world environment.

**Deployment status (2026-12-13):** Five-room heating installation; thermostat refinements are undergoing validation. The five exported production thermostat scripts have been reviewed. This README describes their implemented logic, not a live verification of every running automation or sensor. Sanitized source files have not yet been synchronized to this public repository.

## Room configurations

| Room | Heating configuration | Status |
| --- | --- | --- |
| Living room (Salon) | Klarstein Wonderwall 1200 W, external temperature sensing and direct Shelly switching | Installed; replaces the previous Tuya/API-based heater control |
| Bedroom (Sypialnia) | Klarstein Wonderwall 600 W, Sonoff Zigbee temperature sensor, Shelly switching | Installed |
| Workroom (Pracownia) | Klarstein Wonderwall 600 W, Sonoff Zigbee temperature sensor, Shelly switching | Installed |
| Kitchen (Kuchnia) | Electric heater, external temperature/humidity sensing and Shelly switching | Installed |
| Bathroom (Łazienka) | Electric heater, external temperature/humidity sensing and Shelly switching | Installed |

All five reviewed thermostats use Shelly switches as heater actuators. The living room no longer requires the heater's proprietary API for switching. The system's energy-monitoring architecture uses Shelly switching state, instantaneous power (W) and cumulative energy (kWh) where exposed by the devices; telemetry availability and ingestion must be verified per room.

## Control architecture

```mermaid
flowchart TD
    A[Room temperature and humidity sensors] --> B[Home Assistant]
    D[Day/night schedules and Pyscript] --> B
    B --> C[Temperature threshold helpers]
    B --> E[Shelly local switching]
    E --> F[Electric heaters]
    E --> G[Power and energy telemetry]
    G --> B
    E --> J[Device fault indicators]
    J --> B
    B --> H[InfluxDB time-series storage]
    H --> I[Energy and thermal performance analysis]
```

- Temperature control uses hysteresis: heating is requested below the lower threshold and switched off at or above the upper threshold.
- The five reviewed scripts define their own day/night temperature bands and synchronize the Home Assistant threshold helpers to those values. Manual helper adjustments are therefore not persistent overrides of the scripted schedule.
- All five thermostats are configured for a night period from 22:00 to 06:00, using local system time. Most scripts reevaluate once per minute in addition to state changes; the bedroom uses scheduled boundary and state triggers.
- Living room and kitchen scripts include guards against simultaneous control by legacy Home Assistant automations. The living room additionally requires its legacy automation entity to exist. These guards precede thermostat-level fault checks, so the active controller and its protections must be verified before any migration.
- Current thermostat changes are being validated. No measured energy-saving percentage is claimed yet.

### Configured temperature bands

These are setpoints from the reviewed source code, not measured room temperatures.

| Room | Day (°C) | Night (°C) |
| --- | --- | --- |
| Living room | 20.0–20.5 | 18.5–19.0 |
| Bedroom | 20.0–20.5 | 18.5–19.0 |
| Workroom | 20.0–20.5 | 18.5–19.0 |
| Kitchen | 19.5–20.0 | 18.5–19.0 |
| Bathroom | 20.0–21.0 | 18.5–19.0 |

## Safety and fault detection

The following matrix describes **software checks implemented in the reviewed Pyscript files**, not the full hardware or Home Assistant safety configuration.

| Feature | Living room | Bedroom | Workroom | Kitchen | Bathroom |
| --- | --- | --- | --- | --- | --- |
| Temperature input validation and heater-off request on error | Yes | Yes | Yes | Yes | Yes |
| Four Shelly alarm checks | Yes | Not in script | Not in script | Yes | Yes |
| Explicit Shelly communication-state diagnostic | Yes | Not in script | Not in script | Not in script | Not in script |
| Dedicated fault-state entity | Yes | Not in script | Not in script | Not in script | Not in script |
| Legacy automation conflict guard | Yes | Not in script | Not in script | Yes | Not in script |
| Humidity monitoring and dew-point calculation | Yes | Not in script | Not in script | Yes | Yes |

The four Shelly fault checks cover power overload, overcurrent, overheating and overvoltage. Where implemented, a missing alarm entity or any alarm state other than off results in a heater-off request, provided the Pyscript thermostat is active. All five scripts validate temperature readings against an accepted range of -10 to 50 °C; this is input plausibility checking, not a room-temperature safety limit.

Living room, kitchen and bathroom also calculate dew point using the Magnus approximation and generate a Home Assistant persistent notification when relative humidity remains above 65% for at least 20 minutes. These are environmental diagnostics, not automatic ventilation control.

Bedroom and workroom have a simpler thermostat implementation. Standardizing fault handling, checking sensor freshness, and verifying behavior when devices are unavailable are follow-up engineering tasks. A software switch-off request does not guarantee physical disconnection if communication is lost.

## Tech stack

- **Home lab:** Intel NUC, Linux Mint XFCE, Docker.
- **Automation:** Home Assistant, Python/Pyscript.
- **Messaging and device integration:** Zigbee2MQTT, MQTT, Wi-Fi and Bluetooth.
- **Sensors:** Sonoff SNZB-02D and Xiaomi LYWSD03MMC.
- **Actuation and electricity monitoring:** Shelly devices, including Shelly Plug S Gen3.
- **Time-series storage:** InfluxDB (running).
- **Visualization:** Grafana is a planned option; deployment is not confirmed.

## Python automations

Home Assistant uses the `/config/pyscript/` directory for custom Python automation. The reviewed production snapshot contains:

| File | Responsibility |
| --- | --- |
| `living_room_thermostat.py` | Heating, fault-state reporting, legacy-control guard, humidity and dew point |
| `bedroom_thermostat.py` | Heating, day/night schedule and temperature input validation |
| `workroom_thermostat.py` | Heating, day/night schedule and temperature input validation |
| `kitchen_thermostat.py` | Heating, Shelly alarm checks, legacy-control guard, humidity and dew point |
| `bathroom_thermostat.py` | Heating, Shelly alarm checks, humidity and dew point |

These filenames identify the reviewed private working snapshot; they are not yet links to published files. Earlier repository scripts may differ from the running installation. Do not deploy them over production without a review, backup and validation.

## Data pipeline

1. **Ingestion:** Room environmental measurements and Shelly power/energy telemetry.
2. **Processing:** Home Assistant state management, scheduled temperature bands, hysteresis and room-level diagnostics.
3. **Storage:** InfluxDB time-series data.
4. **Analysis:** Heating runtime, energy consumption, temperature trends and weather-adjusted comparisons.
5. **Validation:** Compare measured energy use and thermal comfort before and after changes. Report actual results only after the validation period.

## Safety and deployment

This is a documentation and software project, not an electrical modification guide. Use properly rated equipment and retain independent manufacturer-required electrical and thermal protections. Home Assistant and Pyscript are not substitutes for those protections. Electrical modifications should be assessed by a qualified professional.

Production credentials, private network addresses, device identifiers, raw household telemetry and Home Assistant storage files should not be published. Review repository history separately for any previously committed secrets.

## Roadmap

- Publish reviewed, sanitized versions of the five thermostat scripts and their configuration dependencies.
- Complete current thermostat validation and document measured energy results before deploying functional changes.
- Verify legacy-controller handover and standardize software fault handling across rooms.
- Evaluate presence-based ECO modes, open-window detection and centralized diagnostics after validation.

## How to run

Installation instructions and sanitized example configuration are pending synchronization with the production files. The current repository is not yet a verified deployable snapshot.

## Changelog

A standalone changelog is pending. See the repository commit history for documentation changes.
