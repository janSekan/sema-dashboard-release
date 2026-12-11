"""Map controller readings for the local installation."""
import os


def pump_temperature_sources():
    if os.getenv("PUMP_SENSOR_PROFILE") == "indoor-on-exchanger":
        return ("temperatures", "tep1"), ("status", "tep4"), None
    return ("status", "tep2"), ("temperatures", "tep1"), ("status", "tep4")


def pump_temperatures(readings):
    """Return indoor, exchanger and hot-water values from parsed readings."""
    return tuple(
        readings[source[0]].get(source[1]) if source else None
        for source in pump_temperature_sources()
    )
