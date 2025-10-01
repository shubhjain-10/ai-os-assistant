import webbrowser
import re

# def open_url(url: str) -> str:
#     """Open a URL in the default web browser."""
#     if not re.match(r'^https?://', url):
#         url = "http://" + url  # auto-correct missing scheme
#     try:
#         webbrowser.open(url)
#         return f"🌐 Opened URL: {url}"
#     except Exception as e:
#         return f"⚠️ Failed to open URL: {e}"


def open_url(url: str) -> str:
    """Open a URL in the default web browser."""
    try:
        url = url.strip()
        if not re.match(r'^https?://', url, re.IGNORECASE):
            url = "http://" + url  # auto-correct missing scheme
        webbrowser.open(url, new=2)  # new=2 → open in new tab if possible
        return f"🌐 Opened URL: {url}"
    except Exception as e:
        return f"⚠️ Failed to open URL: {e}"
