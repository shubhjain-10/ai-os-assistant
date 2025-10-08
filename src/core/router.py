# src/core/router.py

from ast import arg
import sys
import os
import subprocess
from datetime import datetime
import webbrowser
import re

# Add parent src folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from memory.db import remember_fact, recall_fact, recall_all

from core.llm import ask_llm
#from actions import time, open_url, find_file
from actions.launch_app import launch_app
from actions.open_url import open_url
from actions.find_file import find_file
from actions.time import get_time

def parse_intent(message: str):

    """
    Parse user message and detect intent + argument.
    Returns (action, argument) or (None, None) if unknown.
    """
    msg = message.lower()


    # --- open_url first ---
    # Match if message contains a dot (e.g., facebook.com) or starts with http
    url_match = re.search(r"(https?://\S+|\S+\.\S+)", message)
    if msg.startswith("open website") or msg.startswith("go to") or url_match:
        url = message
        # Extract the URL part
        if msg.startswith("open website"):
            url = message[len("open website"):].strip()
        elif msg.startswith("go to"):
            url = message[len("go to"):].strip()
        elif url_match:
            url = url_match.group(0)

        # Add scheme if missing
        if not re.match(r"^https?://", url):
            url = "https://" + url
        return "open_url", url



    # --- launch_app ---
    launch_patterns = ["launch ", "open ", "start "]
    for pat in launch_patterns:
        if msg.startswith(pat):
            app_name = message[len(pat):].strip()
            return "launch_app", app_name


    # # --- open_url ---
    # url_patterns = ["", "go to "]
    # print("website1")
    # for pat in url_patterns:
    #     print("website2")
    #     if msg.startswith(pat) and ("http" in message or "." in message):
    #         url = message[len(pat):].strip()
    #         print("website3")
    #         if "." in url or not url.startswith("http"):
    #             if not url.startswith("http"):
    #                 url = "https://" + url
    #         return "open_url", url

    # --- find_file ---
    find_patterns = ["find ", "search "]
    for pat in find_patterns:
    
        if msg.startswith(pat):
         
            file_name = message[len(pat):].strip()
            return "find_file", file_name

    # --- time ---
    time_patterns = ["what time", "current time", "tell me the time"]
    if any(p in msg for p in time_patterns):
        return "time", None

    return None, None




# /run time today -> get current time
def handle_run(command: str) -> str:
    """Execute a shell command and return its output."""

    action, arg = parse_intent(command)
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

    elif cmd == "open_url" and len(parts) == 2:
        from actions.open_url import open_url
        return open_url(arg)

    elif cmd == "launch_app" and len(parts) == 2:
        from actions.launch_app import launch_app
        return launch_app(arg)

    elif cmd == "find_file" and arg:
        from actions.find_file import find_file
      
        return find_file(arg)

    else:
        return f"⚠️ Unknown command: {command}"
    



def handle_calc(expr: str) -> str:
    """Safely evaluate a math expression."""
    try:
        result = eval(expr, {"__builtins__": {}})
        return f"🧮 Result: {result}"
    except Exception as e:
        return f"⚠️ Calculation error: {e}"

def route_message(user_msg: str, system_prompt: str, root_window=None) -> str:
    """
    Route the message:
    - If starts with /run  → run command
    - If starts with /calc → evaluate math
    - Else                → forward to LLM
    """
    action, arg = parse_intent(user_msg)
    if action:
        if action == "launch_app":
            return launch_app(arg)
        elif action == "open_url":
            return open_url(arg)
        elif action == "find_file":
 
            return find_file(arg, root_window=root_window)
        elif action == "time":
            return get_time()
        else:
            return f"⚠️ Unknown action: {action}"


    if user_msg.startswith("/run"):
        command = user_msg[len("/run"):].strip()
        if not command:
            return "⚠️ Please provide a command after /run."
        return handle_run(command)


    elif user_msg.startswith("/calc"):
        expr = user_msg[len("/calc"):].strip()
        if not expr:
            return "⚠️ Please provide an expression after /calc."
        return handle_calc(expr)
    
    

    else:
        return ask_llm(system_prompt, user_msg) 