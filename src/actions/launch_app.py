import json
import os
import subprocess
import sys

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "app_registry.json")



# def launch_app(app_name):
#     try:
#         if sys.platform.startswith("win"):
#             # First try directly (works for notepad, calc, etc.)
#             try:
#                 subprocess.Popen(app_name, shell=True)
#             except FileNotFoundError:
#                 # If not found, try with "start"
#                 subprocess.Popen(f'start {app_name}', shell=True)
#         return f"✅ Launched {app_name}"
    
#     except Exception as e:
#         return f"⚠️ Failed to launch {app_name}: {e}"



def launch_app(app_name: str) -> str:

    """
    Robust Windows app launcher.
    Works with system apps like Notepad, Calculator, Chrome (if in PATH), or full paths.
    """
    try:
        if sys.platform.startswith("win"):
            # Dictionary of common apps and their default paths
            system_apps = {
                "notepad": r"C:\Windows\System32\notepad.exe",
                "calc": r"C:\Windows\System32\calc.exe",
                "mspaint": r"C:\Windows\System32\mspaint.exe",
            }

            # Use system path if known
            app_key = app_name.lower()
            path = system_apps.get(app_key, None)

            # Try to launch
            if path and os.path.exists(path):
                subprocess.Popen([path])
            else:
                # fallback: try start via shell (works if app is in PATH)
                subprocess.Popen(f'cmd /c start "" "{app_name}"', shell=True)


            return f"✅ Launched {app_name}"

    except Exception as e:
        return f"⚠️ Failed to launch {app_name}: {e}"
