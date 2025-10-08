import json
import os
import subprocess
import sys
import shutil

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "app_registry.json")



# def launch_app(app_name: str) -> str:

#     """
#     Robust Windows app launcher.
#     Works with system apps like Notepad, Calculator, Chrome (if in PATH), or full paths.
#     """
#     try:
#         if sys.platform.startswith("win"):
#             # Dictionary of common apps and their default paths
#             system_apps = {
#                 "notepad": r"C:\Windows\System32\notepad.exe",
#                 "calc": r"C:\Windows\System32\calc.exe",
#                 "mspaint": r"C:\Windows\System32\mspaint.exe",
#             }

#             # Use system path if known
#             app_key = app_name.lower()
#             path = system_apps.get(app_key, None)

#             # Try to launch
#             if path and os.path.exists(path):
#                 subprocess.Popen([path])
#             else:
#                 # fallback: try start via shell (works if app is in PATH)
#                 subprocess.Popen(f'cmd /c start "" "{app_name}"', shell=True)


#             return f"✅ Launched {app_name}"

#     except Exception as e:
#         return f"⚠️ Failed to launch {app_name}: {e}"
    


# def launch_app(app_name):
#     try:
#         # Try launching directly
#         subprocess.Popen(app_name)
#         return f"✅ Launched {app_name}"
#     except FileNotFoundError:
#         try:
#             # Try with start (works for UWP apps & default programs)
#             os.system(f'start "" "{app_name}"')
#             return f"✅ Launched {app_name}"
#         except Exception as e:
#             return f"❌ Could not launch {app_name}: {e}"



# COMMON_DIRS = [
#     r"C:\Program Files",
#     r"C:\Program Files (x86)",
#     r"C:\Windows\System32",
#     os.path.expanduser(r"~\AppData\Local")
# ]

# def launch_app(app_name: str) -> str:
#     app = app_name.lower().replace(" ", "")

#     # Step 1: Try direct exe from PATH
#     exe_path = shutil.which(app)
#     if exe_path and "WindowsApps" not in exe_path:
#         subprocess.Popen([exe_path], shell=True)
#         return f"✅ Launched {app_name} (exe from PATH)"
    
#     if os.system(f"start {app}:") == 0:
#         return f"✅ Launched {app_name} (protocol)"

#     # Step 2: Search common directories for exe
#     for base in COMMON_DIRS:
#         for root, _, files in os.walk(base):
#             for file in files:
#                 if file.lower().startswith(app) and file.endswith(".exe"):
#                     full_path = os.path.join(root, file)
#                     if "WindowsApps" in full_path:  # skip UWP .exe
#                         continue
#                     subprocess.Popen([full_path], shell=True)
#                     return f"✅ Launched {app_name} (found exe)"

#     # Step 3: Try ms-{app}: protocol
#     if os.system(f"start ms-{app}:") == 0:
#         return f"✅ Launched {app_name} (ms-protocol)"

#     # Step 4: Try {app}: protocol
#     # if os.system(f"start {app}:") == 0:
#     #     return f"✅ Launched {app_name} (protocol)"

#     # Step 5: Fail
#     return f"⚠️ Could not launch {app_name}. Check if it’s installed."

# COMMON_DIRS = [
#     r"C:\Program Files",
#     r"C:\Program Files (x86)",
#     r"C:\Windows\System32",
#     os.path.expanduser(r"~\AppData\Local")
# ]


# def launch_uwp(app_name: str) -> bool:
#     """
#     Launch a UWP (Microsoft Store) app by name.
#     Returns True if launched, False if not found.
#     """
#     # PowerShell command to get all installed UWP apps with their PFN
#     try:
#         # Get AppID via PowerShell
#         ps_list_cmd = (
#             'Get-StartApps | '
#             'Where-Object {$_.Name -like "*%s*"} | '
#             'Select-Object -First 1 -ExpandProperty AppID' % app_name
#         )
#         result = subprocess.run(
#             ["powershell", "-Command", ps_list_cmd],
#             capture_output=True, text=True
#         )
#         app_id = result.stdout.strip()
#         if not app_id:
#             return False

#         # Launch UWP via explorer.exe
#         subprocess.run(["explorer.exe", f"shell:AppsFolder\\{app_id}"])
#         return True

#     except Exception as e:
#         print(f"Error launching UWP app: {e}")
#         return False
    
# def launch_app(app_name: str) -> str:
#     app = app_name.lower().replace(" ", "")

#     # Step 1: Try classic exe in PATH
#     exe_path = shutil.which(app)
#     if exe_path:
#         try:
#             subprocess.Popen([exe_path], shell=True)
#             return f"✅ Launched {app_name} (exe from PATH)"
#         except:
#             pass

#     # Step 2: Search common directories for exe
#     for base in COMMON_DIRS:
#         for root, _, files in os.walk(base):
#             for file in files:
#                 if app in file.lower() and file.lower().endswith(".exe"):
#                     full_path = os.path.join(root, file)
#                     try:
#                         subprocess.Popen([full_path], shell=True)
#                         return f"✅ Launched {app_name} (found exe)"
#                     except:
#                         continue

#     # Step 3: Try UWP app via PowerShell
#     if launch_uwp(app_name):
#         return f"✅ Launched {app_name} (UWP via PowerShell)"

#     # Step 4: Fail
#     return f"⚠️ Could not launch {app_name}. App not found or invalid name."



# Common directories to search for EXEs
COMMON_DIRS = [
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Windows\System32",
    os.path.expanduser(r"~\AppData\Local")
]

# Manual dictionary for UWP/Store apps
UWP_APPS = {
    "whatsapp": "explorer.exe shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App",
    "settings": "start ms-settings:",
    "microsoft teams": "explorer.exe shell:AppsFolder\\MSTeams_8wekyb3d8bbwe!MSTeams",
    "teams": "explorer.exe shell:AppsFolder\\MSTeams_8wekyb3d8bbwe!MSTeams",
    "copilot": "start ms-copilot:",
    "store": "start ms-windows-store:"
}

def launch_app(app_name: str) -> str:
    app = app_name.lower().strip()

    # Step 1: Check manual dictionary first
    for key in UWP_APPS:
        if app == key or app.replace(" ", "") == key.replace(" ", ""):
            try:
                os.system(UWP_APPS[key])
                return f"✅ Launched {app_name}"
            except Exception as e:
                return f"⚠️ Failed to launch {app_name}: {e}"

    # Step 2: Try direct exe from PATH
    exe_path = shutil.which(app)
    if exe_path and "WindowsApps" not in exe_path:
        subprocess.Popen([exe_path], shell=True)
        return f"✅ Launched {app_name}"

    # Step 3: Search common directories for exe
    for base in COMMON_DIRS:
        for root, _, files in os.walk(base):
            for file in files:
                if file.lower().startswith(app) and file.endswith(".exe"):
                    full_path = os.path.join(root, file)
                    if "WindowsApps" in full_path:
                        continue  # skip UWP stubs
                    subprocess.Popen([full_path], shell=True)
                    return f"✅ Launched {app_name}"

    # Step 4: Fail
    return f"⚠️ Could not launch {app_name}. App not found or invalid name."
