# Smart Home & Energy Management Platform

A locally hosted IoT platform for residential automation, multi-zone electric heating, energy monitoring and time-series analytics. The project applies industrial IT concepts to a real residential installation, combining sensor integration, feedback control, edge computing and data engineering.

## Project status

**December 2026:** Five-room heating control is operational. Python thermostats have replaced legacy YAML heating automations. InfluxDB ingestion is active; automated reporting and predictive analytics are under development.

## System architecture

```mermaid
flowchart TD
    S[Environmental sensors] --> Z[Zigbee2MQTT]
    Z --> M[Mosquitto MQTT]
    M --> H[Home Assistant]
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
| Field devices | Sonoff sensors, Shelly actuators, Aqara switches |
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

Each room has an independent Python thermostat using temperature feedback, hysteresis and scheduled day/night temperature bands. The current night schedule is 22:00–06:30 local time. Room-specific thresholds are maintained in the source files rather than duplicated here.

### Thermal model

The installation is a useful real-world test environment because individual rooms are thermally coupled. The living room, kitchen and corridor form one connected area; the bedroom and workroom form another. Air exchange between these areas varies with door position. Heat loss through external walls, windows, floors and ceilings affects heating demand. The zones should not be treated as perfectly independent thermal systems.

### Reliability and safety

The thermostat software includes temperature input validation and heater-off requests when invalid readings are detected. Selected rooms also implement Shelly fault checks and humidity/dew-point diagnostics. Fault coverage is not yet standardized across all rooms.

Software shutdown requests cannot guarantee physical disconnection when communication fails. Properly rated equipment and independent electrical and thermal protections are required. This repository is not an electrical modification guide.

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
