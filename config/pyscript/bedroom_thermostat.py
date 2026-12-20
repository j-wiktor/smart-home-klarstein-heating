import datetime

SENSOR_TEMP = "sensor.temperature_sensor_sypialnia"
MIN_TEMP_HELPER = "input_number.temp_min_sypialnia"
MAX_TEMP_HELPER = "input_number.temp_max_sypialnia"
HEATER_SWITCH = "switch.shelly_sypialnia"

ALARMS = [
    "binary_sensor.shelly_sypialnia_przeciazenie_mocowe",
    "binary_sensor.shelly_sypialnia_przeciazenie_pradowe",
    "binary_sensor.shelly_sypialnia_przegrzanie",
    "binary_sensor.shelly_sypialnia_przepiecie"
]

@state_trigger(SENSOR_TEMP, *ALARMS)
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
