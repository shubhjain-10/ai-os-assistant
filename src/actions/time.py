from datetime import datetime

def get_time():
    """Return local time as a formatted string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
