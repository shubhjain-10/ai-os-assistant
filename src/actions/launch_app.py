import json
import os
import subprocess
import sys

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "app_registry.json")

# def run(app_name: str) -> str:
#     """Launch an app from registry."""
#     try:
#         with open(REGISTRY_PATH, "r") as f:
#             registry = json.load(f)

#         if app_name not in registry:
#             return f"⚠️ {app_name} not found. Edit app registry."

#         app_path = registry[app_name]
#         subprocess.Popen(app_path)
#         return f"🚀 Launched app: {app_name}"

#     except Exception as e:
#         return f"⚠️ Failed to launch {app_name}: {e}"
    
# def launch_app(app_name: str) -> str:
#     try:
#         if sys.platform.startswith("win"):
#             subprocess.Popen(app_name, shell=True)

#         return f"✅ Launched app: {app_name}"
#     except Exception as e:
#         return f"❌ Failed to launch {app_name}: {e}"



def launch_app(app_name):
    try:
        if sys.platform.startswith("win"):
            # First try directly (works for notepad, calc, etc.)
            try:
                subprocess.Popen(app_name, shell=True)
            except FileNotFoundError:
                # If not found, try with "start"
                subprocess.Popen(f'start {app_name}', shell=True)
        return f"✅ Launched {app_name}"
    
    except Exception as e:
        return f"⚠️ Failed to launch {app_name}: {e}"
