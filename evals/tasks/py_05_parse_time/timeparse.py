def parse_time(text):
    """Convert "HH:MM" into minutes after midnight, e.g. "01:30" -> 90."""
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)
