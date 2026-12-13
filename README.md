# IoT Smart Heating Control System 🌡️💻

A multi-room electric heating and energy-monitoring project built around Home Assistant, Python (Pyscript), local Shelly control and time-series telemetry. The goal is to improve thermal comfort and energy efficiency while developing practical Data Engineering skills in a real-world environment.

**Deployment status (2026-12-13):** Five-room heating installation; thermostat refinements are undergoing validation. This repository is being reconciled with the running installation. The live Home Assistant configuration is the source of truth until the updated scripts have been exported and reviewed.

## Room configurations

| Room | Heating configuration | Status |
| --- | --- | --- |
| Living room (Salon) | Klarstein Wonderwall 1200 W, external temperature sensing and direct Shelly switching with power/energy telemetry | Installed; replaces the previous Tuya/API-based heater control |
| Bedroom (Sypialnia) | Klarstein Wonderwall 600 W, Sonoff Zigbee temperature sensor, Shelly switching | Installed |
| Workroom (Pracownia) | Klarstein Wonderwall 600 W, Sonoff Zigbee temperature sensor, Shelly switching | Installed |
| Kitchen (Kuchnia) | Electric heater integrated into local heating control | Installed; exact production configuration to be synchronized |
| Bathroom (Łazienka) | Electric heater integrated into local heating control | Installed; exact production configuration to be synchronized |

The living room no longer relies on the heater's proprietary API for switching. Shelly is now an actuator, not only a power monitor. Kitchen and bathroom are no longer future expansion items.

## Control architecture

```mermaid
flowchart TD
    A[Room temperature and humidity sensors] --> B[Home Assistant]
    C[Temperature threshold helpers] --> B
    D[Day/night schedules and Pyscript] --> B
    B --> E[Shelly local switching]
    E --> F[Electric heaters]
    E --> G[Power and energy telemetry]
    G --> B
    B --> H[InfluxDB time-series storage]
    H --> I[Energy and thermal performance analysis]
```

- Room temperature control uses configurable lower and upper thresholds (hysteresis).
- Home Assistant helpers allow temperature adjustments without editing thermostat code.
- Python/Pyscript and Home Assistant automations provide control and day/night scheduling.
- The living-room Shelly exposes switching state, power in watts, cumulative energy in kWh and device fault indicators.
- Humidity and dew-point monitoring are being incorporated into the room-level telemetry; exact implementation coverage must be confirmed against the production scripts.
- Current thermostat changes are being validated. No measured energy-saving percentage is claimed yet.

## Tech stack

- **Home lab:** Intel NUC, Linux Mint XFCE, Docker.
- **Automation:** Home Assistant, Python/Pyscript.
- **Messaging and device integration:** Zigbee2MQTT, MQTT, Wi-Fi and Bluetooth.
- **Sensors:** Sonoff SNZB-02D and Xiaomi LYWSD03MMC.
- **Actuation and electricity monitoring:** Shelly devices, including Shelly Plug S Gen3.
- **Time-series storage:** InfluxDB (running).
- **Visualization:** Grafana is a planned option; deployment is not confirmed.

## Python automations

Home Assistant uses the `/config/pyscript/` directory for custom Python automation. Earlier repository documentation identifies `thermostat_sypialnia.py` and `night_optimizer.py`. Updated production thermostat and scheduling files must be exported from the NUC before the repository can be treated as an exact reproduction of the installation.

Do not deploy the older repository scripts over the running configuration without a review, backup and validation.

## Data pipeline

1. **Ingestion:** Room environmental measurements and Shelly power/energy telemetry.
2. **Processing:** Home Assistant state management, configurable temperature bands and scheduling.
3. **Storage:** InfluxDB time-series data.
4. **Analysis:** Heating runtime, energy consumption, temperature trends and weather-adjusted comparisons.
5. **Validation:** Compare measured energy use and thermal comfort before and after changes. Report actual results only after the validation period.

## Safety and deployment

This is a documentation and software project, not an electrical modification guide. Use properly rated equipment and retain independent manufacturer-required electrical and thermal protections. Home Assistant and Pyscript are not substitutes for those protections. Electrical modifications should be assessed by a qualified professional.

Production credentials, private network addresses, device identifiers, raw household telemetry and Home Assistant storage files should not be published. Review repository history separately for any previously committed secrets.

## Roadmap

- Synchronize the five room thermostat scripts and scheduling logic with the verified NUC configuration.
- Complete the current thermostat validation and document measured energy results.
- Evaluate presence-based ECO modes, open-window detection and centralized diagnostics after validation.

## How to run

Installation instructions and sanitized example configuration are pending synchronization with the production files. The current repository is not yet a verified deployable snapshot.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
