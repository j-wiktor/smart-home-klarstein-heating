
import datetime

# Encje
SENSOR_TEMP = "sensor.temperature_sensor_pracownia_temperature"
HEATER_SWITCH = "switch.shelly_pracownia"
MIN_TEMP_HELPER = "input_number.temp_min_pracownia"
MAX_TEMP_HELPER = "input_number.temp_max_pracownia"


@state_trigger(SENSOR_TEMP)
@time_trigger("startup", "cron(* * * * *)")
def workroom_thermostat_control():

    current_hour = datetime.datetime.now().hour

    # 1. Harmonogram
    if current_hour >= 22 or current_hour < 6:
        target_min, target_max = 18.5, 19.0
        mode = "NIGHT"
    else:
        target_min, target_max = 20.0, 20.5
        mode = "DAY"

    # 2. Zabezpieczenie czujnika temperatury
    try:
        current_temp = float(state.get(SENSOR_TEMP))

        if not -10 <= current_temp <= 50:
            raise ValueError("Invalid temperature")

    except (ValueError, TypeError, NameError):
        service.call(
            "switch", "turn_off",
            entity_id=HEATER_SWITCH
        )
        log.error("WORKROOM: Sensor error - heater disabled")
        return

    # 3. Sterowanie grzejnikiem
    if current_temp < target_min:
        if state.get(HEATER_SWITCH) == "off":
            service.call(
                "switch", "turn_on",
                entity_id=HEATER_SWITCH
            )
            log.info(f"WORKROOM: {mode} - ON ({current_temp} C)")

    elif current_temp >= target_max:
        if state.get(HEATER_SWITCH) != "off":
            service.call(
                "switch", "turn_off",
                entity_id=HEATER_SWITCH
            )
            log.info(f"WORKROOM: {mode} - OFF ({current_temp} C)")

    # 4. Synchronizacja pomocnikow
    try:
        if float(state.get(MIN_TEMP_HELPER)) != target_min:
            service.call(
                "input_number", "set_value",
                entity_id=MIN_TEMP_HELPER,
                value=target_min
            )

        if float(state.get(MAX_TEMP_HELPER)) != target_max:
            service.call(
                "input_number", "set_value",
                entity_id=MAX_TEMP_HELPER,
                value=target_max
            )

    except (ValueError, TypeError, NameError):
        log.warning("WORKROOM: Helper unavailable")

