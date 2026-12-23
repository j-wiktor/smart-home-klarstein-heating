# Smart Home & Energy Management Platform

A locally hosted IoT platform for residential automation, multi-zone electric heating, energy monitoring and time-series analytics. The project applies industrial IT concepts to a real residential installation, combining sensor integration, feedback control, edge computing and data engineering.

## Project status

**December 2026:** Five-room heating control is operational. Python thermostats have replaced legacy YAML heating automations, and entity identifiers and thermostat fault reporting have been standardized. Outdoor temperature and humidity monitoring is operational. All six sensing locations now use Zigbee and a shared sensor-freshness watchdog. Watchdog-based heating lockout is enabled in all five heating zones; the outdoor sensor is monitored for diagnostics only. InfluxDB ingestion is active; automated reporting and predictive analytics are under development.

## System architecture

```mermaid
flowchart TD
    S[Indoor and outdoor Zigbee sensors] --> Z[Zigbee2MQTT]
    Z --> M[Mosquitto MQTT]
    M --> H[Home Assistant]
    H --> W[Sensor freshness watchdog]
    W -->|Diagnostic states| H
    H --> P[Python thermostats / Pyscript]
    P --> H
    H --> A[Shelly actuators]
    A --> R[Electric heaters]
    A -->|Power and energy telemetry| H
    H --> L[Lighting and curtain automation]
    H --> I[InfluxDB]
    I --> Q[Flux queries and data exploration]
```

## Technology stack

| Layer | Technology |
| --- | --- |
| Edge server | Intel NUC, Celeron N2820, 8 GB RAM |
| Operating system | Linux Mint 22.3 |
| Infrastructure | Docker / Docker Compose |
| Automation | Home Assistant 2026.12.2 |
| Control logic | Python / Pyscript 3.0.1 |
| Messaging | Eclipse Mosquitto, MQTT, Zigbee2MQTT |
| Field devices | SONOFF Zigbee temperature/humidity sensors, Shelly actuators, Aqara switches |
| Time-series database | InfluxDB 2.7.12 |
| Query language | Flux |
| Remote access | Tailscale |

## Heating subsystem

| Zone | Heating technology | Nominal power |
| --- | --- | ---: |
| Living room | Infrared panel | 1,200 W |
| Bedroom | Infrared panel | 700 W |
| Workroom | Infrared panel | Approx. 600 W |
| Kitchen | Infrared panel | 700 W |
| Bathroom | Oil-filled electric radiator | 1,500 W |
| **Total** | | **Approx. 4,700 W** |

Each room has an independent Python thermostat using temperature feedback, hysteresis and scheduled day/night temperature bands. The current night schedule is 22:00–06:00 local time. Room-specific thresholds are maintained in the source files rather than duplicated here.

### Architecture decisions: local and standardized heater control

The original heating integration depended on the heaters' built-in Tuya interfaces. In this installation, expiration of the integration key resulted in loss of remote heater control following a power interruption or server restart. This exposed a dependency on vendor-specific authentication and recovery behavior that was undesirable for a heating control system.

The heating control path was therefore migrated to local Shelly switching hardware, bypassing reliance on the built-in Tuya integration for normal heater switching. All five zones now share a consistent actuator interface and Python thermostat logic, including power telemetry and available hardware alarm states. The design prioritizes local operation, replaceable components and predictable recovery over reliance on vendor credentials or cloud services. This describes the observed installation-specific failure and design response, not a general claim about all Tuya products. Physical heater operation and independent electrical and thermal protections still need to be verified.

### Thermal model

![Schematic apartment layout with five heating zones](docs/heating-floor-plan.svg)

*Functional layout (not to scale), based on the installation's earlier thermal diagram. The hatched area represents the open passage below the bedroom, workroom and kitchen.*

The installation is a useful real-world test environment because individual rooms are thermally coupled. The living room, kitchen and corridor form one connected area; the bedroom and workroom form another. Air exchange between these areas varies with door position. Heat loss through external walls, windows, floors and ceilings affects heating demand. The zones should not be treated as perfectly independent thermal systems.

### Reliability and safety

All five thermostats now share a baseline of temperature validation, Shelly alarm checks (power overload, overcurrent, overheating and overvoltage), actuator availability checks and room-specific fault states. Missing or non-clear alarm states and invalid temperature readings cause a heater-off request. Each thermostat is evaluated at startup, on relevant state changes and once per minute. The living room, kitchen and bathroom also calculate dew point and monitor prolonged high humidity.

### Shared sensor-freshness watchdog

[`no_data_safety.py`](config/pyscript/no_data_safety.py) evaluates sensor data at startup and once per minute, publishing per-location diagnostic states and recording status transitions in the log.

- `ok`: effective data age below 600 seconds.
- `warning`: age from 600 seconds up to the 900-second threshold.
- `sensor_stale`: age at or above 900 seconds.
- `sensor_error`: required sensor or timestamp data unavailable.

For all six sensing locations, the effective age is the greater of Home Assistant's `last_reported` age and the Zigbee2MQTT `last_seen` age. This helps identify communication loss even when a bridge restart refreshes Home Assistant's report timestamp without a new device message. `last_seen` indicates device communication, not necessarily a new temperature measurement; cached temperature values remain a limitation.

| Location | Freshness checks | Watchdog response |
| --- | --- | --- |
| All five indoor zones | HA report + Zigbee last seen | Thermostat lockout and heater-off request |
| Outdoors | HA report + Zigbee last seen | Diagnostics only |

All five thermostats also check both timestamps directly before normal heater control. A warning does not by itself block heating; an invalid or expired report does. Normal hysteresis control resumes when valid data and the other fault checks permit it.

### Validation and testing

Manual fault-injection tests using sensor battery removal verified lockout and recovery in the bedroom, workroom, kitchen and bathroom. A separate Zigbee2MQTT restart test in the workroom verified that an old `last_seen` timestamp prevented a falsely refreshed HA report from clearing the lockout. Outdoor sensor communication-loss detection and recovery have also been observed.

The installation operator also confirmed performing a physical battery-removal fault-injection test on the living room sensor after migration. Normal operation of the migrated sensor and its watchdog integration was verified using live temperature, report age, communication age, diagnostic mode, fault state and actuator state.

Software shutdown requests cannot guarantee physical disconnection when communication fails. Properly rated equipment and independent electrical and thermal protections are required. This repository is not an electrical modification guide.

## Environmental monitoring

The indoor sensor network consists of five SONOFF SNZB-02D Zigbee temperature/humidity sensors. A SONOFF SNZB-02WD (IP65) temperature/humidity sensor has been added outdoors, in a sheltered location, to provide an external environmental reference for future heat-loss and energy-consumption analysis. Its watchdog reports communication faults without controlling the heaters.

### Sensor migration and reporting standardization

The living room's Xiaomi Bluetooth sensor was replaced with a SONOFF SNZB-02D because its differing reporting cadence repeatedly exceeded the shared freshness thresholds. Maintaining separate Bluetooth RSSI checks and device-specific freshness logic increased implementation and maintenance complexity. Migrating to the same indoor sensor model allowed the Bluetooth-specific watchdog branch to be removed and communication monitoring to be unified without raising the existing warning or lockout thresholds.

The target Zigbee reporting configuration is:

| Parameter | Temperature | Relative humidity |
| --- | ---: | ---: |
| Minimum reporting interval | 10 s | 10 s |
| Maximum reporting interval | 300 s | 300 s |
| Reportable change | 0.1 °C | 1 percentage point |

Temperature entities use the MQTT discovery option `force_update: true`, Zigbee2MQTT exposes `last_seen: ISO_8601`, and `cache_state_send_on_startup: false` disables startup publication of cached state. Both HA report age and the Zigbee communication timestamp are checked; neither guarantees that every incoming message contains an independently fresh temperature measurement. Actual reporting cadence is monitored rather than assumed to be guaranteed.

### Known issue: reporting configuration reset after battery replacement

Log analysis on 22 December 2026 identified unexpected watchdog activations associated with extended reporting intervals. In a reproducible test on an indoor SONOFF SNZB-02D (firmware 2.3.0), battery removal and reinsertion reverted the configured reporting parameters to their defaults. The temperature maximum reporting interval returned to 3,600 seconds rather than the intended 300 seconds.

Maintenance procedure after battery replacement:

1. Wake the sensor and inspect its reporting configuration in Zigbee2MQTT.
2. Restore the target temperature and humidity reporting parameters if necessary.
3. Read back the configuration from the device and verify that the changes were accepted.
4. Monitor actual reporting intervals and watchdog status.

Following manual restoration of the Zigbee reporting configuration, Home Assistant logs from 00:00 through 11:25 local time on 23 December contained no freshness warning or stale-state transitions for the five then-installed SONOFF sensors. The still-active Xiaomi Bluetooth sensor produced 52 warning transitions and five stale-state transitions in the same interval. These observations support the configuration change and hardware migration; they do not establish long-term reliability or guarantee identical reset behavior across every model.

### Standardized entity identifiers

Room-specific identifiers use a consistent ASCII naming convention, avoiding device-address-based names and redundant suffixes. Examples:

| Entity pattern | Purpose |
| --- | --- |
| `sensor.temperature_sensor_<room>` | Temperature |
| `sensor.humidity_sensor_<room>` | Relative humidity |
| `sensor.temperature_sensor_<room>_last_seen` | Zigbee communication timestamp |
| `switch.shelly_<room>` | Heater actuator (indoor zones only) |
| `pyscript.awaria_<room>` | Thermostat fault state (indoor zones only) |
| `pyscript.no_data_<room>` | Sensor freshness / communication diagnostic |

Existing room identifiers include `salon`, `sypialnia`, `pracownia`, `kuchnia`, `lazienka` and `zewnatrz` (outdoors). The thermostat scripts and shared watchdog use the same naming convention.

## Home automation

Home Assistant also integrates lighting and motorized curtains. Curtain automation uses sunrise and sunset events. Heating control is maintained separately in Python, avoiding competing legacy YAML thermostats in the running installation.

## Energy monitoring and data engineering

The platform collects environmental measurements and available Shelly power and energy telemetry into InfluxDB. Flux queries support exploration of temperature trends and energy consumption. Telemetry coverage and data quality must be validated per device.

## Repository structure

```text
.
├── config/
│   ├── automations.yaml
│   ├── configuration.yaml
│   └── pyscript/
│       ├── bathroom_thermostat.py
│       ├── bedroom_thermostat.py
│       ├── kitchen_thermostat.py
│       ├── living_room_thermostat.py
│       ├── no_data_safety.py
│       └── workroom_thermostat.py
├── mosquitto_config/
├── docker-compose.yml
├── .gitignore
└── README.md
```

The tree above highlights the project-owned source files. The repository documents a real installation, not a turnkey deployment package. Device-specific configuration and dependencies must be reviewed before reuse.

## Engineering focus

This project demonstrates practical integration of edge infrastructure, IoT messaging, Python control logic, time-series storage and operational monitoring. Its long-term objective is to develop a measurable, reliable and extensible energy-management platform using techniques relevant to Industrial IT, building automation and OT/IT integration.

## License

See [LICENSE](LICENSE).
