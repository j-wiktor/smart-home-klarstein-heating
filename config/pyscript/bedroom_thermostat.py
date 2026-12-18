import datetime

SENSOR_TEMP = "sensor.temperature_sensor_sypialnia_temperature"
MIN_TEMP_HELPER = "input_number.temp_min_sypialnia"
MAX_TEMP_HELPER = "input_number.temp_max_sypialnia"
HEATER_SWITCH = "switch.shelly_sypialnia"

@state_trigger(SENSOR_TEMP, MIN_TEMP_HELPER, MAX_TEMP_HELPER)
@time_trigger("startup", "once(22:00)", "once(06:00)")
def bedroom_thermostat_control():

    current_hour = datetime.datetime.now().hour

    # 1. Harmonogram
    if current_hour >= 22 or current_hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 20.0, 20.5
        mode = "DAY"

    # 2. Zabezpieczenie czujnika
    try:
        current_temp = float(state.get(SENSOR_TEMP))
        if not -10 <= current_temp <= 50:
            raise ValueError("Invalid temperature")
    except (ValueError, TypeError):
        service.call("switch", "turn_off", entity_id=HEATER_SWITCH)
        log.error("BEDROOM: Sensor error - heater disabled")
        return

    # 3. Synchronizacja suwakow
    if state.get(MIN_TEMP_HELPER) != str(target_min):
        service.call("input_number", "set_value",
                     entity_id=MIN_TEMP_HELPER,
                     value=target_min)

    if state.get(MAX_TEMP_HELPER) != str(target_max):
        service.call("input_number", "set_value",
                     entity_id=MAX_TEMP_HELPER,
                     value=target_max)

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
