
import datetime
import math

# Encje salonu
SENSOR_TEMP = "sensor.temperature_humidity_sensor_68ff_temperatura"
SENSOR_HUM = "sensor.temperature_humidity_sensor_68ff_wilgotnosc"

MIN_HELPER = "input_number.temp_min_salon"
MAX_HELPER = "input_number.temp_max_salon"

HEATER = "switch.shelly_promiennik"
OLD_AUTOMATION = "automation.termostat_salon"

ALARMS = [
    "binary_sensor.shelly_promiennik_przeciazenie_mocowe",
    "binary_sensor.shelly_promiennik_przeciazenie_pradowe",
    "binary_sensor.shelly_promiennik_przegrzanie",
    "binary_sensor.shelly_promiennik_przepiecie"
]

humidity_since = None
humidity_alert = False


# 1. TERMOSTAT SALONU

@state_trigger(SENSOR_TEMP, OLD_AUTOMATION, *ALARMS)
@time_trigger("startup", "cron(* * * * *)")
def living_room_thermostat_control():

    # Zabezpieczenie przed konfliktem automatyzacji
    if not state.exist(OLD_AUTOMATION):
        log.error("SALON: Nie znaleziono starej automatyzacji")
        return

    if state.get(OLD_AUTOMATION) != "off":
        return

    # Harmonogram
    hour = datetime.datetime.now().hour

    if hour >= 22 or hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 20.0, 20.5
        mode = "DAY"

    # Kontrola alarmow Shelly
    for alarm in ALARMS:
        if not state.exist(alarm) or state.get(alarm) != "off":

            state.set("pyscript.awaria_salon", alarm)

            service.call(
                "switch", "turn_off",
                entity_id=HEATER
            )

            log.error(f"SALON: Safety lock - {alarm}")
            return

    # Kontrola czujnika temperatury
    try:
        temperature = float(state.get(SENSOR_TEMP))

        if not -10 <= temperature <= 50:
            raise ValueError("Invalid temperature")

    except (ValueError, TypeError, NameError):

        state.set("pyscript.awaria_salon", "sensor_error")

        service.call(
            "switch", "turn_off",
            entity_id=HEATER
        )

        log.error("SALON: Blad czujnika temperatury")
        return

    # Kontrola komunikacji z Shelly
    if state.get(HEATER) not in ("on", "off"):
        state.set("pyscript.awaria_salon", "shelly_unavailable")
        log.error("SALON: Brak komunikacji z Shelly")
        return

    # Brak wykrytych awarii
    state.set("pyscript.awaria_salon", "off")

    # Sterowanie grzejnikiem
    if temperature < target_min:

        if state.get(HEATER) == "off":
            service.call(
                "switch", "turn_on",
                entity_id=HEATER
            )

            log.info(f"SALON: {mode} - ON ({temperature} C)")

    elif temperature >= target_max:

        if state.get(HEATER) == "on":
            service.call(
                "switch", "turn_off",
                entity_id=HEATER
            )

            log.info(f"SALON: {mode} - OFF ({temperature} C)")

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
        log.warning("SALON: Blad odczytu pomocnikow")


# 2. MONITOROWANIE WILGOTNOSCI

@state_trigger(SENSOR_HUM, SENSOR_TEMP)
@time_trigger("startup", "cron(* * * * *)")
def living_room_humidity_control():

    global humidity_since, humidity_alert

    # Kontrola odczytow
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

        state.set(
            "pyscript.punkt_rosy_salon",
            "unavailable"
        )

        return

    # Obliczanie punktu rosy
    a = 17.62
    b = 243.12

    gamma = math.log(humidity / 100) + (
        a * temperature / (b + temperature)
    )

    dew_point = b * gamma / (a - gamma)

    state.set(
        "pyscript.punkt_rosy_salon",
        round(dew_point, 1),
        new_attributes={
            "friendly_name": "Salon - punkt rosy",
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
                title="Salon - wysoka wilgotnosc",
                message=f"Wilgotnosc: {humidity}%. Sprawdz wentylacje.",
                notification_id="living_room_humidity"
            )

            log.warning(f"SALON: Wysoka wilgotnosc ({humidity}%)")

    else:
        humidity_since = None
        humidity_alert = False

