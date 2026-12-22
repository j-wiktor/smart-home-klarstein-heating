
import datetime
import math

# Encje
SENSOR_TEMP = "sensor.temperature_sensor_lazienka"
SENSOR_HUM = "sensor.humidity_sensor_lazienka"

MIN_HELPER = "input_number.temp_min_lazienka"
MAX_HELPER = "input_number.temp_max_lazienka"

HEATER = "switch.shelly_lazienka"
WATCHDOG = "pyscript.no_data_lazienka"
LAST_SEEN = "sensor.temperature_sensor_lazienka_last_seen"
ALARMS = [
    "binary_sensor.shelly_lazienka_przeciazenie_mocowe",
    "binary_sensor.shelly_lazienka_przeciazenie_pradowe",
    "binary_sensor.shelly_lazienka_przegrzanie",
    "binary_sensor.shelly_lazienka_przepiecie"
]

humidity_since = None
humidity_alert = False


# 1. TERMOSTAT LAZIENKI

@state_trigger(SENSOR_TEMP, WATCHDOG, LAST_SEEN, *ALARMS)
@time_trigger("startup", "cron(* * * * *)")
def bathroom_thermostat_control():

    hour = datetime.datetime.now().hour

    # Harmonogram
    if hour >= 22 or hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 19.0, 19.5
        mode = "DAY"

    # Zabezpieczenia Shelly
    for alarm in ALARMS:
        if not state.exist(alarm) or state.get(alarm) != "off":
            state.set("pyscript.awaria_lazienka", alarm)
            service.call("switch", "turn_off", entity_id=HEATER)
            log.error(f"BATHROOM: Safety lock - {alarm}")
            return

    # Zabezpieczenie watchdog
    try:
        watchdog_status = state.get(WATCHDOG)

        if watchdog_status not in ("ok", "warning"):
            raise ValueError("Watchdog lock")

        now = datetime.datetime.now(datetime.timezone.utc)

        report_age = (
            now - state.get(SENSOR_TEMP).last_reported
        ).total_seconds()

        last_seen = datetime.datetime.fromisoformat(
            str(state.get(LAST_SEEN))
        )

        last_seen_age = (now - last_seen).total_seconds()

        if not 0 <= report_age < 900:
            raise ValueError("Temperature data stale")

        if not 0 <= last_seen_age < 900:
            raise ValueError("Communication lost")

    except Exception as e:
        state.set("pyscript.awaria_lazienka", "watchdog_lock")
        service.call("switch", "turn_off", entity_id=HEATER)
        log.error(f"BATHROOM: Watchdog lock - {e}")
        return

    # Zabezpieczenie czujnika temperatury
    try:
        temperature = float(state.get(SENSOR_TEMP))

        if not -10 <= temperature <= 50:
            raise ValueError("Invalid temperature")

    except (ValueError, TypeError, NameError):
        state.set("pyscript.awaria_lazienka", "sensor_error")
        service.call("switch", "turn_off", entity_id=HEATER)
        log.error("BATHROOM: Temperature sensor error")
        return

    # Kontrola komunikacji z Shelly
    if not state.exist(HEATER) or state.get(HEATER) not in ("on", "off"):
        state.set("pyscript.awaria_lazienka", "shelly_unavailable")
        log.error("BATHROOM: Shelly unavailable")
        return
    # Brak wykrytych awarii
    state.set("pyscript.awaria_lazienka", "off")
    # Sterowanie grzejnikiem
    if temperature < target_min:
        if state.get(HEATER) == "off":
            service.call("switch", "turn_on", entity_id=HEATER)
            log.info(f"BATHROOM: {mode} - ON ({temperature} C)")

    elif temperature >= target_max:
        if state.get(HEATER) != "off":
            service.call("switch", "turn_off", entity_id=HEATER)
            log.info(f"BATHROOM: {mode} - OFF ({temperature} C)")

    # Synchronizacja pomocnikow
    try:
        if float(state.get(MIN_HELPER)) != target_min:
            service.call(
                "input_number", "set_value",
                entity_id=MIN_HELPER,
                value=target_min
            )

        if float(state.get(MAX_HELPER)) != target_max:
            service.call(
                "input_number", "set_value",
                entity_id=MAX_HELPER,
                value=target_max
            )

    except (ValueError, TypeError, NameError):
        log.warning("BATHROOM: Helper unavailable")


# 2. MONITOROWANIE WILGOTNOSCI

@state_trigger(SENSOR_HUM, SENSOR_TEMP)
@time_trigger("startup", "cron(* * * * *)")
def bathroom_humidity_control():

    global humidity_since, humidity_alert

    try:
        humidity = float(state.get(SENSOR_HUM))
        temperature = float(state.get(SENSOR_TEMP))

        if not 0 < humidity <= 100:
            raise ValueError("Invalid humidity")

        if not -10 <= temperature <= 50:
            raise ValueError("Invalid temperature")

    except (ValueError, TypeError, NameError):
        humidity_since = None
        humidity_alert = False
        state.set("pyscript.punkt_rosy_lazienka", "unavailable")
        return

    # Obliczanie punktu rosy
    a = 17.62
    b = 243.12

    gamma = math.log(humidity / 100) + (
        a * temperature / (b + temperature)
    )

    dew_point = b * gamma / (a - gamma)

    state.set(
        "pyscript.punkt_rosy_lazienka",
        round(dew_point, 1),
        new_attributes={
            "friendly_name": "Lazienka - punkt rosy",
            "unit_of_measurement": "°C",
            "device_class": "temperature",
            "icon": "mdi:water-thermometer"
        }
    )

    # Kontrola wysokiej wilgotnosci
    now = datetime.datetime.now()

    if humidity > 65:

        if humidity_since is None:
            humidity_since = now

        minutes = (now - humidity_since).total_seconds() / 60

        if minutes >= 20 and not humidity_alert:

            humidity_alert = True

            service.call(
                "persistent_notification", "create",
                title="Lazienka - wysoka wilgotnosc",
                message=f"Wilgotnosc: {humidity}%. Sprawdz wentylacje.",
                notification_id="bathroom_humidity"
            )

            log.warning(f"BATHROOM: High humidity ({humidity}%)")

    else:
        humidity_since = None
        humidity_alert = False
