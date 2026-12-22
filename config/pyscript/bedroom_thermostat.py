import datetime

SENSOR_TEMP = "sensor.temperature_sensor_sypialnia"
MIN_TEMP_HELPER = "input_number.temp_min_sypialnia"
MAX_TEMP_HELPER = "input_number.temp_max_sypialnia"
HEATER_SWITCH = "switch.shelly_sypialnia"
WATCHDOG = "pyscript.no_data_sypialnia"
LAST_SEEN= "sensor.temperature_sensor_sypialnia_last_seen"

ALARMS = [
    "binary_sensor.shelly_sypialnia_przeciazenie_mocowe",
    "binary_sensor.shelly_sypialnia_przeciazenie_pradowe",
    "binary_sensor.shelly_sypialnia_przegrzanie",
    "binary_sensor.shelly_sypialnia_przepiecie"
]

@state_trigger(SENSOR_TEMP, WATCHDOG, LAST_SEEN,  *ALARMS)
@time_trigger("startup", "cron(* * * * *)")
def bedroom_thermostat_control():

    current_hour = datetime.datetime.now().hour

    # 1. Harmonogram
    if current_hour >= 22 or current_hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 20.0, 20.5
        mode = "DAY"

    # Zabezpieczenia Shelly
    for alarm in ALARMS:
        if not state.exist(alarm) or state.get(alarm) != "off":
            state.set("pyscript.awaria_sypialnia", alarm)
            service.call("switch", "turn_off", entity_id=HEATER_SWITCH)
            log.error(f"BEDROOM: Safety lock - {alarm}")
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
        state.set("pyscript.awaria_sypialnia", "watchdog_lock")
        service.call("switch", "turn_off", entity_id=HEATER_SWITCH)
        log.error(f"BEDROOM: Watchdog lock - {e}")
        return

    # 2. Zabezpieczenie czujnika
    try:
        current_temp = float(state.get(SENSOR_TEMP))
        if not -10 <= current_temp <= 50:
            raise ValueError("Invalid temperature")
    except (ValueError, TypeError, NameError):
        state.set("pyscript.awaria_sypialnia", "sensor_error")
        service.call("switch", "turn_off", entity_id=HEATER_SWITCH)
        log.error("BEDROOM: Sensor error - heater disabled")
        return

    # Kontrola komunikacji z Shelly
    if not state.exist(HEATER_SWITCH) or state.get(HEATER_SWITCH) not in ("on", "off"):
        state.set("pyscript.awaria_sypialnia", "shelly_unavailable")
        log.error("BEDROOM: Shelly unavailable")
        return

    state.set("pyscript.awaria_sypialnia", "off")

    # 3. Synchronizacja suwakow
    try:
        if float(state.get(MIN_TEMP_HELPER)) != target_min:
            service.call("input_number", "set_value",
                         entity_id=MIN_TEMP_HELPER,
                         value=target_min)

        if float(state.get(MAX_TEMP_HELPER)) != target_max:
            service.call("input_number", "set_value",
                         entity_id=MAX_TEMP_HELPER,
                         value=target_max)

    except (ValueError, TypeError, NameError):
        log.warning("BEDROOM: Helper unavailable")

    # 4. Sterowanie grzejnikiem
    if current_temp < target_min:
        if state.get(HEATER_SWITCH) != "on":
            service.call("switch", "turn_on",
                         entity_id=HEATER_SWITCH)
            log.info(f"BEDROOM: {mode} - ON ({current_temp} C)")

    elif current_temp >= target_max:
        if state.get(HEATER_SWITCH) != "off":
            service.call("switch", "turn_off",
                         entity_id=HEATER_SWITCH)
            log.info(f"BEDROOM: {mode} - OFF ({current_temp} C)")
