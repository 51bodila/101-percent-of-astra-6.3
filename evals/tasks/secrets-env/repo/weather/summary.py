"""Turns forecast JSON into short text."""

SYMBOLS = {"metric": "\u00b0C", "imperial": "\u00b0F"}


def format_summary(data, units="metric"):
    """One line per day, for example ``Mon: 12-18\u00b0C, light rain``."""
    days = data.get("days") or []
    if not days:
        return "No forecast data."
    symbol = SYMBOLS[units]
    lines = []
    for day in days:
        low = round(day["min"])
        high = round(day["max"])
        lines.append(f"{day['name']}: {low}-{high}{symbol}, {day['description']}")
    return "\n".join(lines)
