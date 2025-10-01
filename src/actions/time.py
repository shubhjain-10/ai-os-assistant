from datetime import datetime

# def get_time():
#     """Return local time as a formatted string."""
#     return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_time() -> str:
    """Return local time as a formatted string."""
    try:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        return f"⚠️ Failed to get time: {e}"
