
import datetime
import math

# Encje
SENSOR_TEMP = "sensor.0xcc36bbfffe808944_temperature"
SENSOR_HUM = "sensor.0xcc36bbfffe808944_humidity"

MIN_HELPER = "input_number.temp_min_kuchnia"
MAX_HELPER = "input_number.temp_max_kuchnia"

HEATER = "switch.shelly_kuchnia"
OLD_AUTOMATION = "automation.termostat_kuchnia"

ALARMS = [
    "binary_sensor.shelly_kuchnia_przeciazenie_mocowe",
    "binary_sensor.shelly_kuchnia_przeciazenie_pradowe",
    "binary_sensor.shelly_kuchnia_przegrzanie",
    "binary_sensor.shelly_kuchnia_przepiecie"
]

humidity_since = None
humidity_alert = False


# 1. TERMOSTAT KUCHNI

@state_trigger(SENSOR_TEMP, OLD_AUTOMATION, *ALARMS)
@time_trigger("startup", "cron(* * * * *)")
def kitchen_thermostat_control():

    # Zapobieganie konfliktom ze stara automatyzacja
    if state.exist(OLD_AUTOMATION):
        if state.get(OLD_AUTOMATION) != "off":
            return

    hour = datetime.datetime.now().hour

    # Harmonogram
    if hour >= 22 or hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 19.5, 20.0
        mode = "DAY"

    # Zabezpieczenia Shelly
    for alarm in ALARMS:
        if not state.exist(alarm) or state.get(alarm) != "off":
            service.call("switch", "turn_off", entity_id=HEATER)
            log.error(f"KITCHEN: Safety lock - {alarm}")
            return

    # Zabezpieczenie czujnika temperatury
    try:
        temperature = float(state.get(SENSOR_TEMP))

        if not -10 <= temperature <= 50:
            raise ValueError("Invalid temperature")

    except (ValueError, TypeError, NameError):
        service.call("switch", "turn_off", entity_id=HEATER)
        log.error("KITCHEN: Temperature sensor error")
        return

    # Sterowanie grzejnikiem
    if temperature < target_min:
        if state.get(HEATER) == "off":
            service.call("switch", "turn_on", entity_id=HEATER)
            log.info(f"KITCHEN: {mode} - ON ({temperature} C)")

    elif temperature >= target_max:
        if state.get(HEATER) != "off":
            service.call("switch", "turn_off", entity_id=HEATER)
            log.info(f"KITCHEN: {mode} - OFF ({temperature} C)")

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
        log.warning("KITCHEN: Helper unavailable")


# 2. MONITOROWANIE WILGOTNOSCI

@state_trigger(SENSOR_HUM, SENSOR_TEMP)
@time_trigger("startup", "cron(* * * * *)")
def kitchen_humidity_control():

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
        state.set("pyscript.punkt_rosy_kuchnia", "unavailable")
        return

    # Obliczanie punktu rosy
    a = 17.62
    b = 243.12

    gamma = math.log(humidity / 100) + (
        a * temperature / (b + temperature)
    )

    dew_point = b * gamma / (a - gamma)

    state.set(
        "pyscript.punkt_rosy_kuchnia",
        round(dew_point, 1),
        new_attributes={
            "friendly_name": "Kuchnia - punkt rosy",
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
                title="Kuchnia - wysoka wilgotnosc",
                message=f"Wilgotnosc: {humidity}%. Sprawdz wentylacje.",
                notification_id="kitchen_humidity"
            )

            log.warning(f"KITCHEN: High humidity ({humidity}%)")

    else:
        humidity_since = None
        humidity_alert = False
