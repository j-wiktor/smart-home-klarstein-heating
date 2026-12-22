
import datetime

ROOMS = [
    "salon",
    "sypialnia",
    "pracownia",
    "kuchnia",
    "lazienka",
    "zewnatrz",
]

WARNING_TIMEOUT = 600
BLOCK_TIMEOUT = 900


def get_sensor_age(entity):
    try:
        if not state.exist(entity):
            return None

        sensor = state.get(entity)

        if sensor in ("unknown", "unavailable"):
            return None

        now = datetime.datetime.now(datetime.timezone.utc)
        age = (now - sensor.last_reported).total_seconds()

        return max(0, int(age))

    except Exception:
        return None

def get_last_seen_age(entity):
    try:
        if not state.exist(entity):
            return None

        timestamp = datetime.datetime.fromisoformat(
            str(state.get(entity))
        )

        now = datetime.datetime.now(datetime.timezone.utc)
        age = (now - timestamp).total_seconds()

        if age < 0:
            return None

        return int(age)

    except Exception:
        return None

@time_trigger("startup", "cron(* * * * *)")
def no_data_safety():

    for room in ROOMS:
        sensor = f"sensor.temperature_sensor_{room}"
        diagnostic = f"pyscript.no_data_{room}"

        report_age = get_sensor_age(sensor)
        last_seen_age = None
        age = report_age

        if room in ("pracownia", "sypialnia", "zewnatrz", "kuchnia", "lazienka"):
            last_seen_age = get_last_seen_age(
                f"sensor.temperature_sensor_{room}_last_seen"
            )
            if report_age is None or last_seen_age is None:
                age = None
            else:
                age = max(report_age, last_seen_age)

        if age is None:
            status = "sensor_error"
        elif age >= BLOCK_TIMEOUT:
            status = "sensor_stale"
        elif age >= WARNING_TIMEOUT:
            status = "warning"
        else:
            status = "ok"

        rssi_age = None

        if room == "salon":
            rssi_age = get_sensor_age(
                "sensor.signal_strength_salon"
            )

            if rssi_age is None or rssi_age >= BLOCK_TIMEOUT:
                status = "communication_lost"

        previous = (
            state.get(diagnostic)
            if state.exist(diagnostic)
            else None
        )

        state.set(
            diagnostic,
            status,
            new_attributes={
                "sensor": sensor,
                "age_seconds": age,
		"report_age_seconds": report_age,
                "last_seen_age_seconds": last_seen_age,
                "rssi_age_seconds": rssi_age,
                "warning_timeout": WARNING_TIMEOUT,
                "block_timeout": BLOCK_TIMEOUT,
                "diagnostic_only": room not in ("pracownia", "sypialnia", "kuchnia", "lazienka"),
            },
        )

        if previous != status:
            log.warning(
                f"Watchdog {room}: {status}, "
                f"wiek raportu: {age} s"
            )
