# src/core/router.py

from ast import arg
import sys
import os
import subprocess
from datetime import datetime
import webbrowser

# Add parent src folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from memory.db import remember_fact, recall_fact, recall_all

from core.llm import ask_llm
from actions import time, open_url, launch_app, find_file


# /run time today -> get current time
def handle_run(command: str) -> str:
    """Execute a shell command and return its output."""
    parts = command.strip().split(maxsplit=2) # time today -> ["time", "today"]

    if not parts:
        return "⚠️ No command provided."

    cmd = parts[0].lower() # time
    arg = parts[1] if len(parts) > 1 else None # today

    # --- memory commands ---
    if cmd == "remember" and len(parts) == 3:
        return remember_fact(parts[1], parts[2])
    elif cmd == "recall" and len(parts) >= 2:
        if parts[1].lower() == "all":
            return recall_all()
        return recall_fact(parts[1])
    
    # --- other existing handlers (time, open_url, etc.) ---
    elif cmd == "time":
        from actions.time import get_time
        return get_time()

    elif cmd == "open_url123" and len(parts) == 2:
        from actions.open_url import open_url
        return open_url(parts[1])

    elif cmd == "launch_app" and len(parts) == 2:
        from actions.launch_app import launch_app
        return launch_app(parts[1])

    elif cmd == "find_file" and len(parts) == 2:
        from actions.find_file import find_file
        return find_file(parts[1])

    else:
        return f"⚠️ Unknown command: {command}"




    # try:
    #     # If it's a known GUI app, launch with Popen
    #     gui_apps = ["notepad", "calc", "mspaint"]
    #     if command.split()[0] in gui_apps:
    #         subprocess.Popen(command, shell=True)
    #         return f"✅ Launched app: {command}"
        
    #     # Otherwise treat as shell command
    #     result = subprocess.check_output(command, shell=True, stderr=subprocess.STDOUT, text=True, timeout=5)
    #     return f"✅ Command output:\n{result.strip()}"
    # except subprocess.CalledProcessError as e:
    #     return f"❌ Command failed:\n{e.output.strip()}"
    # except Exception as e:
    #     return f"⚠️ Error: {str(e)}"

def handle_calc(expr: str) -> str:
    """Safely evaluate a math expression."""
    try:
        result = eval(expr, {"__builtins__": {}})
        return f"🧮 Result: {result}"
    except Exception as e:
        return f"⚠️ Calculation error: {e}"

def route_message(user_msg: str, system_prompt: str) -> str:
    """
    Route the message:
    - If starts with /run  → run command
    - If starts with /calc → evaluate math
    - Else                → forward to LLM
    """

    if user_msg.startswith("/run"):
        command = user_msg[len("/run"):].strip()
        if not command:
            return "⚠️ Please provide a command after /run."
        return handle_run(command)

    
        # parts = command.split(maxsplit=1)
        # cmd = parts[0].lower()
        # arg = parts[1] if len(parts) > 1 else None

        # # Time
        # if cmd == "time":
        #     from actions.time import get_time
        #     return get_time()

        # # Open URL
        # elif cmd == "open_url" and arg:
        #     from actions.open_url import open_url
        #     return open_url(arg)

        # # Launch app
        # elif cmd == "launch_app" and arg:
        #     from actions.launch_app import launch_app
        #     return launch_app(arg)

        # # Find file
        # elif cmd == "find_file" and arg:
        #     from actions.find_file import find_file
        #     return find_file(arg)

        # # Memory commands
        # elif cmd == "remember" and arg:
        #     key_value = arg.split(maxsplit=1)
        #     if len(key_value) < 2:
        #         return "⚠️ Usage: /run remember <key> <value>"
        #     key, value = key_value
        #     return remember(key, value)

        # elif cmd == "recall" and arg:
        #     if arg.lower() == "all":
        #         rows = recall_all()
        #         if rows:
        #             return "\n".join([f"{r[0]}: {r[1]} ({r[2]})" for r in rows])
        #         else:
        #             return "⚠️ No memories stored."
        #     else:
        #         return recall(arg)

        # else:
        #     return f"⚠️ Unknown command: {command}" 

    elif user_msg.startswith("/calc"):
        expr = user_msg[len("/calc"):].strip()
        if not expr:
            return "⚠️ Please provide an expression after /calc."
        return handle_calc(expr)
    
    

    else:
        return ask_llm(system_prompt, user_msg)