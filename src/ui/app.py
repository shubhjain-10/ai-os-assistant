#AI OS ASSISTANT

from email import header
from email.mime import text
import tkinter as tk
from tkinter import scrolledtext, simpledialog
import sqlite3
from openai import OpenAI
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import threading
import json
from datetime import datetime
import io
import re
import subprocess
import webbrowser
import glob
import time
import tkinter.ttk as ttk
import customtkinter as ctk
import os
import sounddevice as sd
from scipy.io.wavfile import write
import whisper
import tempfile
from faster_whisper import WhisperModel
import pyttsx3
from tkinter import messagebox

import warnings
warnings.filterwarnings("ignore", message="FP16 is not supported on CPU; using FP32 instead")


from dotenv import load_dotenv

load_dotenv()  # Load .env file if present

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))  # adds 'src' to path
from core.llm import ask_llm    
from core.router import route_message

from memory.db import init_db
init_db()


# ---------------- OpenAI Setup ----------------
client = OpenAI(api_key= os.getenv("OPENAI_API_KEY"))  # ✅ replace with your key or env variable

# def chat_with_gpt(messages):
#     # system prompt is the first message
#     system_prompt = messages[0]["content"] if messages else "You are a helpful chatbot."
#     user_message = messages[-1]["content"] if messages else ""
#     reply = ask_llm(system_prompt, user_message)
#     return reply


# ---------------- SQLite Memory ----------------
def init_db():
    conn = sqlite3.connect("memory.db")
    cursor = conn.cursor()
    cursor.execute(
        "CREATE TABLE IF NOT EXISTS memory (key TEXT PRIMARY KEY, value TEXT)"
    )
    conn.commit()
    return conn

def save_fact(conn, key, value):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO memory (key, value) VALUES (?, ?)", (key, value)
    )
    conn.commit()

def get_fact(conn, key):
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM memory WHERE key=?", (key,))
    result = cursor.fetchone()
    return result[0] if result else None

MEMORY_FILE = "memory.json"

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    print("No existing memory file found. Starting fresh.")
    return {"sessions": [], "summary": ""}

def save_memory(memory):
    print("Saving memory...")
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        print("Writing to memory.json...")
        json.dump(memory, f, indent=2)

def summarize_session(session_messages):
    # Load existing memory
    memory_file = "memory.json"
    if not os.path.exists(memory_file):
        print("exists1")
        memory_data = {"sessions": [], "summary": ""}
    else:
        print("exists2")
        with open(memory_file, "r") as f:
            print("exists3")
            memory_data = json.load(f)

    # Create a summary for this session
    summary = " | ".join([f"{m['role']}: {m['content']}" for m in session_messages])
    memory_data["sessions"].append(summary)
    print("Session summary created.")
    # Update the overall summary
    all_sessions_text = " ".join(memory_data["sessions"])
    memory_data["summary"] = f"Summary of all sessions so far: {all_sessions_text[:300]}..."  # short preview
    print("Overall summary updated.")
    # Save back to memory.json
    with open(MEMORY_FILE, "w") as f:
        print("Saving to memory.json...")
        json.dump(memory_data, f, indent=2)
    
    return summary

def update_memory(messages):
    print("Updating memory...")
    memory = load_memory()
    session_summary = summarize_session(messages)

    # Combine with previous memory summary
    combined_prompt = f"""
Previous summary:
{memory['summary']}

  

New session summary:
{session_summary}


Update and shorten the overall summary to keep it concise but informative:
"""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": combined_prompt}],
        max_tokens=150
    )

    print("LLM response received.")
    updated_summary = response.choices[0].message.content.strip()

    # Save updates
    memory["sessions"].append(session_summary)
    memory["summary"] = updated_summary
    save_memory(memory)
    print("Memory updated and saved.")

    return updated_summary





PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Ensure data folder exists inside PROJECT root
LOG_DIR = os.path.join(PROJECT_ROOT, "data")
os.makedirs(LOG_DIR, exist_ok=True)

# Log file path
log_file = os.path.join(LOG_DIR, "app.log")
logger = logging.getLogger("chatbot_logger")
logger.setLevel(logging.INFO)

handler = RotatingFileHandler(
    log_file, maxBytes=5*1024*1024, backupCount=3
)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

# ---- Dark mode theme colors ----
BG_COLOR = "#1E1E1E"
USER_COLOR = "#0B93F6"      # Bright blue for user
BOT_COLOR = "#262D31"       # Dark gray bubble
TEXT_COLOR = "#FFFFFF"
ACCENT_COLOR = "#128C7E"

# ---------------- GUI ----------------
class ChatbotUI:
    def __init__(self, root):

        self.root = root
        self.root.title("AI Chatbot")

        self.whisper_model = WhisperModel("base")

        self.tts_engine = pyttsx3.init()
        self.is_voice_mode = False  # Tracks if mic mode is active
        self.is_listening = False  # Tracks if mic is actively recording
        self.is_speaking = False   # Tracks if TTS is currently playing

        
        voices = self.tts_engine.getProperty('voices')
        self.tts_engine.setProperty('voice', voices[1].id)  # 0=male, 1=female (varies)
        self.tts_engine.setProperty('rate', 180)  # speed
        

        # ---------------- Transcript setup ----------------
        TRANSCRIPT_DIR = os.path.join(PROJECT_ROOT, "data", "transcripts")
        os.makedirs(TRANSCRIPT_DIR, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.transcript_file = os.path.join(TRANSCRIPT_DIR, f"{timestamp}.jsonl")


        self.conn = init_db()
        self.messages = [{"role": "system", "content": "You are a helpful chatbot."}]

        root.title("AI Chatbot")
        root.geometry("500x600")
        root.config(bg=BG_COLOR)

        # # SIDEBAR
        # self.sidebar_frame = tk.Frame(root, width=150, bg="#f0f0f0")
        # self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        # tk.Label(self.sidebar_frame, text="Commands", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=5)

        # # Time button
        # tk.Button(self.sidebar_frame, text="Time", command=self.show_time).pack(fill=tk.X, pady=2)

        # # Open URL button
        # tk.Button(self.sidebar_frame, text="Open URL", command=self.prompt_open_url).pack(fill=tk.X, pady=2)

        # # Launch App dropdown + button
        # apps = ["notepad", "calc", "mspaint"]
        # self.launch_app_var = tk.StringVar()
        # self.launch_app_var.set(apps[0])
        # tk.OptionMenu(self.sidebar_frame, self.launch_app_var, *apps).pack(fill=tk.X, pady=2)
        # tk.Button(self.sidebar_frame, text="Launch App", command=self.launch_selected_app).pack(fill=tk.X, pady=2)

        # # Find File button
        # tk.Button(self.sidebar_frame, text="Find File", command=self.prompt_find_file).pack(fill=tk.X, pady=2)

        # Remove or comment out your sidebar_frame code

       # ---- Top frame for status indicator ----
        self.status_frame = tk.Frame(root, height=30, bg=BG_COLOR)  # same as chat background
        self.status_frame.pack(fill=tk.X, pady=(5, 0))  # small padding at top

        self.status_indicator = tk.Canvas(self.status_frame, width=20, height=20, bg=BG_COLOR, highlightthickness=0)
        self.status_indicator.pack(side=tk.RIGHT, padx=10, pady=5)
        self.update_status("green")  # Default: all OK

        # ---- Top frame for big command button (below status) ----
        top_frame = tk.Frame(root, bg=BG_COLOR)
        top_frame.pack(side=tk.TOP, anchor="ne", padx=10, pady=(5, 10))  # below indicator

        # ---- Big command dropdown button ----
        self.commands_button = tk.Menubutton(
            top_frame,
            text="Commands ▼",  # Downward arrow
            bg=ACCENT_COLOR,
            fg="white",
            font=("Arial", 12, "bold"),
            relief="raised",
            padx=12,
            pady=6
        )
        self.commands_button.pack()

        # ---- Menu for Menubutton ----
        commands_menu = tk.Menu(self.commands_button, tearoff=0, bg=BG_COLOR, fg=TEXT_COLOR, font=("Arial", 11))
        self.commands_button.config(menu=commands_menu)

        # Add commands to dropdown
        commands_menu.add_command(label="Show Time", command=self.show_time)
        commands_menu.add_command(label="Open URL", command=self.prompt_open_url)

        # Launch App submenu
        apps = ["notepad", "calc", "mspaint"]
        launch_menu = tk.Menu(commands_menu, tearoff=0, bg=BG_COLOR, fg=TEXT_COLOR, font=("Arial", 11))
        for app in apps:
            launch_menu.add_command(label=app, command=lambda a=app: self.launch_selected_app(a))
        commands_menu.add_cascade(label="Launch App", menu=launch_menu)

        # Find File
        commands_menu.add_command(label="Find File", command=self.prompt_find_file)


        # Chat display
        self.chat_display = scrolledtext.ScrolledText(root, state='disabled',bg=BG_COLOR, fg=TEXT_COLOR, wrap='word', font=("Arial", 12), relief='flat')
        self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        

        # self.chat_display = scrolledtext.ScrolledText(root, state='disabled')
        # self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Multi-line expanding input box
        self.user_input = tk.Text(root, bg="#2C2F33", fg="white", insertbackground="white",
                                relief="flat", font=("Arial", 15), height=1, wrap="word")
        self.user_input.pack(padx=10, pady=5, fill=tk.X)
        self.user_input.bind("<Return>", self._on_enter)
        self.user_input.bind("<KeyRelease>", self._auto_resize_input) 


        # Button frame (Send + Mic together)
        btn_frame = tk.Frame(root, bg=BG_COLOR)
        btn_frame.pack(padx=10, pady=5)
        self.btn_frame = btn_frame

        self._listening_animation_running = False

        # Send button
        send_btn = tk.Button(btn_frame, text="Send", command=self.send_message,
                     bg=ACCENT_COLOR, fg="white", relief="flat", font=("Arial", 11, "bold"))
        send_btn.pack(side=tk.LEFT, padx=5)

        # 🎤 Mic Button
        mic_btn = tk.Button(btn_frame, text="🎤 Mic", command=self.mic_input,
                            bg=ACCENT_COLOR, fg="white", relief="flat", font=("Arial", 11, "bold"))
        mic_btn.pack(side=tk.LEFT, padx=5)
        self.mic_btn = mic_btn  # Now correctly defined before assigning

        # ❌ Cancel mic button (hidden initially)
        self.cancel_mic_btn = tk.Button(btn_frame, text="❌ Cancel", command=self.cancel_mic,
                                        bg="#d9534f", fg="white", relief="flat", font=("Arial", 11, "bold"))
        self.cancel_mic_btn.pack(side=tk.LEFT, padx=5)
        self.cancel_mic_btn.pack_forget()

        # 🛑 Stop Speaking button (hidden initially)
        self.stop_tts_btn = tk.Button(btn_frame, text="🛑 Stop", command=self.stop_speaking,
                                    bg="#d9534f", fg="white", relief="flat", font=("Arial", 11, "bold"))
        self.stop_tts_btn.pack(side=tk.LEFT, padx=5)
        self.stop_tts_btn.pack_forget()



        self.log_visible = False

        # Toggle button
        self.toggle_log_btn = tk.Button(root, text="Show Logs", command=self.toggle_logs)
        self.toggle_log_btn.pack(pady=5)

        # Log display (hidden initially)
        self.log_display = scrolledtext.ScrolledText(root, height=8, state='disabled')
        self.log_display.pack(padx=10, pady=5, fill=tk.X)
        self.log_display.pack_forget()  # hide initially
   

        # Start periodic log update
        self.update_log_display()
       

        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        LOG_DIR = os.path.join(BASE_DIR, "..", "data")
        self.log_file = log_file

        self.display_message("🤖", "Hello! I am your chatbot. Type 'exit' to quit.")

    def _auto_resize_input(self, event=None):
        """Auto-expand input box as user types (including wrapped text)."""
        widget = self.user_input
        widget.update_idletasks()

        # Get pixel height of content
        try:
            content_height = widget.count("1.0", "end", "ypixels")[0]
            line_height = widget.dlineinfo("1.0")[3] if widget.dlineinfo("1.0") else 20
            new_height = max(1, min(6, int((content_height + line_height - 1) / line_height)))
            widget.config(height=new_height)
        except Exception:
            pass
        self.user_input.bind("<KeyRelease>", self._auto_resize_input)


    def _on_enter(self, event):
        """Send message when Enter is pressed (Shift+Enter makes a new line)."""
        if event.state & 0x0001:  # Shift is held down
            return  # allow newline
        self.send_message()
        return "break"  # prevent newline insertion


    def update_status(self, color: str):
        """Update top-bar status indicator color"""
        self.status_indicator.delete("all")  # Clear previous
        self.status_indicator.create_oval(2, 2, 18, 18, fill=color)

    # Example usage: call this whenever a subsystem changes state
    def check_subsystems(self):
        # For demonstration, you could dynamically set colors based on real checks
        try:
            # Example: STT check
            stt_ok = True  # replace with actual check
            if stt_ok:
                self.update_status("green")
            else:
                self.update_status("orange")
        except Exception as e:
            self.update_status("red")

    def toggle_logs(self):
        if self.log_visible:
            self.log_display.pack_forget()
            self.toggle_log_btn.config(text="Show Logs")
        else:
            self.log_display.pack(padx=10, pady=5, fill=tk.X)
            self.toggle_log_btn.config(text="Hide Logs")
        self.log_visible = not self.log_visible

    def update_log_display(self):
        try:
            # Read last 100 lines from app.log
           
            with open(self.log_file, "r", encoding="utf-8") as f:
               
                lines = f.readlines()
           
            self.log_display.config(state='normal')
            self.log_display.delete(1.0, tk.END)
            self.log_display.insert(tk.END, "".join(lines))
            self.log_display.config(state='disabled')
            self.log_display.see(tk.END)
        except Exception as e:
            pass
        # Update every 2 seconds
        self.chat_display.after(2000, self.update_log_display)


    def display_message(self, sender, message):

        """Display user or bot messages with rounded chat bubbles and Unicode support."""

        def open_link(event,url) :
            webbrowser.open(url)

        # ✅ Enable Unicode so math/chem symbols display properly
        try:
            message = str(message).encode('utf-8').decode('utf-8')
        except Exception:
            pass

        # Create a container frame for the bubble
        bubble_frame = tk.Frame(self.chat_display, bg=BG_COLOR)

        # --- Style setup ---
        if sender == "You":
            bubble_color = USER_COLOR
            anchor_side = "center"   # ✅ Centered user messages
            justify_side = "center"
        else:
            bubble_color = BOT_COLOR
            anchor_side = "w"        # ✅ Bot replies on left
            justify_side = "left"

        content_frame = tk.Frame(bubble_frame, bg=bubble_color, padx=14, pady=12)
        content_frame.pack(anchor=anchor_side, padx=8, pady=5, ipadx=6, ipady=4)

        # --- Split text and URLs ---
        parts = re.split(r"(https?://[^\s\)\]\}>]+)", message)

        for part in parts:
            if re.match(r"https?://[^\s]+", part):
                # ✅ Link part
                link_label = tk.Label(
                    content_frame,
                    text=part,
                    fg="lightblue",
                    bg=bubble_color,
                    font=("Segoe UI", 12, "underline"),
                    cursor="hand2",
                    wraplength=550,
                    justify=justify_side
                )
                link_label.pack(anchor=anchor_side, fill="x")
                link_label.bind("<Button-1>", lambda e, link=part.rstrip('.,);]}>'): open_link(e, link))
            else:
                # ✅ Normal text part
                text_label = tk.Label(
                    content_frame,
                    text=part,
                    fg=TEXT_COLOR,
                    bg=bubble_color,
                    font=("Segoe UI", 12),
                    wraplength=550,
                    justify=justify_side
                )
                text_label.pack(anchor=anchor_side, fill="x")

        # # --- Create a text bubble ---
        # msg_text = tk.Text(
        #     bubble_frame,
        #     bg=bubble_color,
        #     fg=TEXT_COLOR,
        #     wrap = "word",
        #     padx=14,
        #     pady=8,
        #     font=("Segoe UI", 12),
        #     relief="flat",
        #     bd=0,
        #     height = 1,
        #     width = 40
        # )

        # msg_text.insert("1.0", message)
        # # Resize height to fit content
        # msg_text.update_idletasks()
        # lines = int(msg_text.index('end-1c').split('.')[0])
        # msg_text.config(height=lines)
        # msg_text.config(state="disabled")  # read-only
        # msg_text.pack(anchor=anchor_side, padx=8, pady=5, ipadx=6, ipady=4)

        btn_frame = tk.Frame(bubble_frame, bg=BG_COLOR)
        btn_frame.pack(anchor=anchor_side, pady=(2, 0))
        

        # --- Rounded edges simulation ---
        # msg_label.config(highlightbackground=BG_COLOR, highlightthickness=1)
        # msg_label.pack(anchor=anchor_side, padx=8, pady=5, ipadx=6, ipady=4)

        # url_pattern = r"https?://[^\s]+"
        # urls = re.findall(url_pattern, message)
        # for url in urls:
        #     start_idx = msg_text.search(url, "1.0", tk.END)
        #     if start_idx:
        #         end_idx = f"{start_idx}+{len(url)}c"
        #         msg_text.tag_add(url, start_idx, end_idx)
        #         msg_text.tag_config(url, foreground="blue", underline=True)
        #         msg_text.tag_bind(url, "<Button-1>", lambda e, link=url: webbrowser.open(link))

        # --- Add to chat display ---
        self.chat_display.config(state='normal')
        self.chat_display.window_create(tk.END, window=bubble_frame)
        self.chat_display.insert(tk.END, "\n\n\n")
        self.chat_display.config(state='disabled')
        self.chat_display.see(tk.END)
        

        # self.chat_display.config(state='normal')
        # self.chat_display.insert(tk.END, f"{sender}: {message}\n")
        # self.chat_display.config(state='disabled')
        # self.chat_display.see(tk.END)
        # self.messages.append({"role": "assistant" if sender == "🤖" else "user", "content": message})

        # ---- Smooth Toast ----
        def show_toast(msg):
            toast = tk.Label(self.root, text=msg, bg="#333", fg="white", font=("Arial", 9))
            toast.place(relx=0.5, rely=0.95, anchor="center")
            toast.after(1500, toast.destroy)

        def copy_text():
            self.root.clipboard_clear()
            self.root.clipboard_append(message)
            self.root.update()  # now it stays after closing 

            # Smooth toast instead of messagebox (non-blocking)
            toast = tk.Label(self.root, text="✅ Copied!", bg="#333", fg="white", font=("Arial", 9))
            toast.place(relx=0.5, rely=0.95, anchor="center")
            self.root.after(1000, toast.destroy)

        def edit_message():
            # Replace label with editable entry
            edit_window = tk.Toplevel(self.root)
            edit_window.title("Edit Message")
            edit_window.config(bg=BG_COLOR)
            edit_window.geometry("400x150")

            tk.Label(edit_window, text="Edit your message:", bg=BG_COLOR, fg="white").pack(pady=5)
            entry = tk.Entry(edit_window, bg="#2C2F33", fg="white", relief="flat", font=("Arial", 12))
            entry.insert(0, message)
            entry.pack(padx=10, pady=10, fill=tk.X)

            def save_edit():
                new_text = entry.get().strip()
                if new_text:
                    edit_window.destroy()
                # Resend the updated message
                    self.display_message("You", new_text)
                    self.save_transcript("user", new_text)
                    threading.Thread(target=lambda: self._resend_edited_message(new_text), daemon=True).start()
            tk.Button(edit_window, text="Save", command=save_edit, bg=ACCENT_COLOR, fg="white", relief="flat").pack(pady=5)

        copy_btn = tk.Button(btn_frame, text="📋 Copy", command=copy_text, bg=BG_COLOR, fg="white", relief="flat", font=("Arial", 9))
        copy_btn.pack(side="left", padx=3)

        # Only user messages can be edited
        if sender == "You":
            edit_btn = tk.Button(btn_frame, text="✏️ Edit", command=edit_message, bg=BG_COLOR, fg="white", relief="flat", font=("Arial", 9))
            edit_btn.pack(side="left", padx=3)

        # --- Pack message bubble last ---
        bubble_frame.pack(anchor=anchor_side, padx=10, pady=(2, 0))

        # --- Add to chat display ---
        self.chat_display.config(state='normal')
        self.chat_display.window_create(tk.END, window=bubble_frame)
        self.chat_display.insert(tk.END, "\n")
        self.chat_display.config(state='disabled')
        self.chat_display.see(tk.END)


    def save_transcript(self, role, content):
    #Append a message to the session transcript JSONL file.
        entry = {"role": role, "content": content, "timestamp": datetime.now().isoformat()}
        try:
            with open(self.transcript_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            logger.error(f"Failed to save transcript: {e}")

    

    def send_message(self, event=None):
        user_msg = self.user_input.get("1.0", "end-1c").strip()

        if not user_msg:
            return

        should_speak = getattr(self, "_auto_speak", False)
        self._auto_speak = False  # reset after use
        # Display user message in GUI
        #self.insert_message(user_msg, "user")
        self.display_message("You", user_msg)
        self.save_transcript("user", user_msg)
        self.user_input.delete("1.0", tk.END)
        logger.info(f"User: {user_msg}")
        for h in logger.handlers:
            h.flush()

        # Disable input while waiting for LLM
        self.user_input.config(state='disabled')

        # Handle memory commands immediately
        if user_msg.lower().startswith("remember"):
            try:
                _, key, _, value = user_msg.split(" ", 3)
                save_fact(self.conn, key, value)
                reply = f"I will remember your {key} is {value}."
                self.display_message("🤖", f"I will remember your {key} is {value}.")
                self.display_message("🤖", reply)
                self.save_transcript("assistant", reply)
                logger.info(f"Memory saved: {key} = {value}")
            except:
                self.display_message("🤖", "Usage: remember <key> is <value>")
                logger.warning("Incorrect remember command format")
            self.user_input.config(state='normal')
            return

        if user_msg.lower().startswith("what is") and len(user_msg.split()) == 3:
            key = user_msg.split(" ", 2)[-1]
            value = get_fact(self.conn, key)
            if value:
                self.display_message("🤖", f"Your {key} is {value}.")
                logger.info(f"Memory retrieved: {key} = {value}")
            else:
                self.display_message("🤖", f"I don't know your {key} yet.")
                logger.info(f"Memory missing for key: {key}")
            self.user_input.config(state='normal')
            return

        # Exit commands
        if user_msg.lower() in ["exit", "quit"]:
            self.display_message("🤖", "Goodbye!")
            print(1)
            # root.quit()
            # return
            try:
                update_memory(self.messages)
                print(2)
                self.display_message("🤖", "Session summary saved to memory.")
    
            except Exception as e:
                self.display_message("🤖", f"Failed to save session summary: {e}")
                logger.error(f"Memory update failed: {e}")
                print("Update memory failed:", e)   # <-- print full exception
                import traceback
                traceback.print_exc()  
                
        # ---------------------------------------

            root.quit()
            return

        # ---------------- Threaded LLM call ----------------
        def call_llm():
            try:
                # Load system prompt
                BASE_DIR = os.path.dirname(os.path.abspath(__file__))
                system_prompt_path = os.path.join(BASE_DIR, "..", "core", "system_prompt.txt")
                

                with open(system_prompt_path, "r", encoding="utf-8") as f:
                    system_prompt = f.read().strip()

                # LLM processing started: show degraded status
                self.update_status("orange")

                # Call LLM
                reply = route_message(user_msg, system_prompt, self.root)

                # LLM succeeded
                self.update_status("green")

            except Exception as e:
                reply = f"Error: {e}"
                logger.error(f"GPT error: {e}")
                self.update_status("red")

            # Update GUI with assistant reply
            self.display_message("🤖", reply)
            self.save_transcript("assistant", reply)
            self.messages.append({"role": "assistant", "content": reply})


            # Handle TTS if voice mode was active
            if should_speak:
                print(f"[DEBUG] TTS starting for reply: {reply[:50]}...")
                try:
                    self.is_speaking = True
                    self.stop_tts_btn.pack(side=tk.LEFT, padx=5)
                    self._show_speaking_label()
                    self._update_action_buttons()

                    # Cleanup previous engine if active
                    try:
                        if hasattr(self, 'tts_engine'):
                            self.tts_engine.stop()
                            del self.tts_engine
                            print("[DEBUG] Old TTS engine cleaned up")
                    except Exception:
                        pass

                    self.tts_engine = pyttsx3.init()
                    self.tts_engine.say(reply)
                    self.tts_engine.runAndWait()

                except Exception as e:
                    print(f"[ERROR] TTS failed: {e}")
                finally:
                    self.is_speaking = False
                    self.stop_tts_btn.pack_forget()
                    self._hide_speaking_label()
                    self._update_action_buttons()

         

            def strip_emojis(text: str) -> str:
                """Remove emojis/unicode characters so Windows logging doesn't break"""
                if text is None:
                    return ""
                return re.sub(r'[^\x00-\x7F]+', '', str(text))

            # ...

            safe_reply = strip_emojis(str(reply) if reply is not None else "")
            logger.info(f"GPT: {safe_reply}")

            
            for h in logger.handlers:
                h.flush()

            # Re-enable input
            self.user_input.config(state='normal')

        # Start LLM in a separate thread (prevents blocking GUI)
        threading.Thread(target=call_llm, daemon=True).     start()

    def _resend_edited_message(self, new_text):
        """Handles re-sending an edited user message and showing bot's reply."""
        try:

            self.user_input.config(state='disabled')

            BASE_DIR = os.path.dirname(os.path.abspath(__file__))
            system_prompt_path = os.path.join(BASE_DIR, "..", "core", "system_prompt.txt")
            with open(system_prompt_path, "r", encoding="utf-8") as f:
                system_prompt = f.read().strip()

            # 🔶 Update status to 'processing'
            self.update_status("orange")

            # Call your same routing logic
            reply = route_message(new_text, system_prompt, self.root)

            # 🔷 Update status back to OK
            self.update_status("green")

            # Display bot response and log it
            self.display_message("🤖", reply)
            self.save_transcript("assistant", reply)

        except Exception as e:
            self.display_message("🤖", f"Error: {e}")
            logger.error(f"Edited message error: {e}")
            self.update_status("red")
        finally:
            self.user_input.config(state='normal')


    def enter_recording_mode(self):
        """Hide text input, send, mic, and log toggle; show recording indicator"""
        try:
            # Hide input, send, mic, and log toggle buttons
            if hasattr(self, "user_input"):
                self.user_input.pack_forget()
            for widget in self.root.pack_slaves():
                if isinstance(widget, tk.Frame):  # hides the button frame (send + mic)
                    if any(isinstance(child, tk.Button) for child in widget.winfo_children()):
                        widget.pack_forget()
            if hasattr(self, "toggle_log_btn"):
                self.toggle_log_btn.pack_forget()

            # Show recording label
            self.recording_label = tk.Label(
                self.root,
                text="🎙 Listening... Speak now!",
                font=("Helvetica", 14, "bold"),
                fg="red",
                bg=BG_COLOR
            )
            self.recording_label.pack(pady=20)
            self.root.update()
        except Exception as e:
            print(f"Error entering recording mode: {e}")

            
    def exit_recording_mode(self):
        """Restore text input, send, mic, and log toggle after recording"""
        try:
            # Remove recording label
            if hasattr(self, "recording_label"):
                self.recording_label.destroy()

            # Restore input box
            if hasattr(self, "user_input"):
                self.user_input.pack(padx=10, pady=5, fill=tk.X)

            # Restore button frame (Send + Mic)
            btn_frame = None
            for widget in self.root.pack_slaves():
                if isinstance(widget, tk.Frame) and not widget.winfo_children()[0].winfo_class() == "Frame":
                    btn_frame = widget
                    break

            if btn_frame:
                btn_frame.pack(padx=10, pady=5)

            # Restore toggle log button
            if hasattr(self, "toggle_log_btn"):
                self.toggle_log_btn.pack(pady=5)

            self.root.update()
        except Exception as e:
            print(f"Error exiting recording mode: {e}")

    def _animate_listening(self, step=0):
        """Update listening label with animated dots"""
        if not self._listening_animation_running:
            return  # Stop animation
        
         # Stop if the label doesn't exist anymore
        if not hasattr(self, "listening_label") or not self.listening_label.winfo_exists():
            self._listening_animation_running = False
            return
        
         # Wave effect using 3 dots: cycle through positions
        wave_patterns = ["🎙 Listening   ", "🎙 Listening.  ", "🎙 Listening.. ", "🎙 Listening..."]
        pattern = wave_patterns[step % len(wave_patterns)]
        self.listening_label.config(text=pattern)
        self.root.after(400, self._animate_listening, step + 1)  # update every 400ms

        # dots = '.' * (dot_count % 4)  # 0..3 dots
        # self.listening_label.config(text=f"🎙 Listening{dots}")
        # dot_count += 1
        # self.root.after(500, self._animate_listening, dot_count)  # Update every 500ms

    def _show_speaking_label(self):
        """Display an animated 'Speaking...' label while TTS runs"""
        self.speaking_label = tk.Label(
            self.root,
            text="🔊 Speaking",
            font=("Arial", 12, "bold"),
            fg="blue",
            bg=BG_COLOR
        )
        print("Showing speaking label...")
        self.speaking_label.pack(pady=10)
        self._speaking_animation_running = True
        self._animate_speaking(step=0)

    def _animate_speaking(self, step=0):
        print("Animating speaking label...")
        """Animate speaking label with dots"""
        if not getattr(self, "_speaking_animation_running", False):
            print("Stopping speaking label animation.")
            return
        if not hasattr(self, "speaking_label") or not self.speaking_label.winfo_exists():
            print("Speaking label no longer exists. Stopping animation.")
            return
        print("Updating speaking label...")
        patterns = ["🔊 Speaking   ", "🔊 Speaking.  ", "🔊 Speaking.. ", "🔊 Speaking..."]
        self.speaking_label.config(text=patterns[step % len(patterns)])
        self.root.after(400, self._animate_speaking, step + 1)

    def _hide_speaking_label(self):
        """Remove speaking label"""
        self._speaking_animation_running = False
        if hasattr(self, "speaking_label") and self.speaking_label.winfo_exists():
            self.speaking_label.destroy()


    def _end_listening_ui(self):
        """Remove listening label and restore full UI"""
        self._listening_animation_running = False  # Stop the animation
        # if hasattr(self, "_listening_animation_id"):
        #     self.root.after_cancel(self._listening_animation_id)

        # Then remove the label if it exists
        if hasattr(self, "listening_label") and self.listening_label.winfo_exists():
            self.listening_label.destroy()

        self.is_listening = False
        self._update_action_buttons()

        # Finally restore buttons and text box
        self.restore_ui_after_mic()


    # 🔴 New Mic Button Function (Placeholder for now)
    def mic_input(self):

        """Start recording via Whisper and show Cancel button."""
        if self.is_listening:
            return  # already listening
        self.is_listening = True
        self._auto_speak = True 
        self.is_voice_mode = True  # Enable voice mode
        self.is_speaking = False
        self._update_action_buttons()
        self.mic_btn.pack_forget()
        self.cancel_mic_btn.pack(side=tk.LEFT, padx=5)
        self.update_status("orange")
        self.display_message("🤖", "🎙 Listening... (press Cancel to stop)")

        threading.Thread(target=self._record_and_transcribe, daemon=True).start()

    def cancel_mic(self):
        """Cancel microphone recording."""
        if not self.is_listening:
            return
        self.is_listening = False
        self.cancel_mic_btn.pack_forget()
        self.mic_btn.pack(side=tk.LEFT, padx=5)
        self.update_status("green")
        self.display_message("🤖", "❌ Recording cancelled.")
        self._update_action_buttons()
    
    def stop_speaking(self):
        """Immediately stop TTS playback."""
        if self.is_speaking and hasattr(self, 'tts_engine'):
            self.tts_engine.stop()
            self.is_speaking = False
            self.stop_tts_btn.pack_forget()
            self._hide_speaking_label()
            print("[DEBUG] TTS stopped by user")
            self.display_message("🤖", "🔇 Speech stopped.")


    def restore_ui_after_mic(self):
        """Show input, buttons, and logs again after mic recording"""
        self.user_input.pack(padx=10, pady=5, fill=tk.X)
        self.btn_frame.pack(padx=10, pady=5)
        self.toggle_log_btn.pack(pady=5)

    def _update_action_buttons(self):
        """Show only the relevant button: Mic / Cancel / Stop"""
        if self.is_listening:
            self.mic_btn.pack_forget()
            self.stop_tts_btn.pack_forget()
            self.cancel_mic_btn.pack(side=tk.LEFT, padx=5)
        elif self.is_speaking:
            self.mic_btn.pack_forget()
            self.cancel_mic_btn.pack_forget()
            self.stop_tts_btn.pack(side=tk.LEFT, padx=5)
        else:
            # Idle state
            self.cancel_mic_btn.pack_forget()
            self.stop_tts_btn.pack_forget()
            self.mic_btn.pack(side=tk.LEFT, padx=5)
    
    # def _end_listening_ui(self):
    #     self._listening_animation_running = False
    #     # """Remove listening label and restore full UI"""
    #     if hasattr(self, "listening_label") and self.listening_label.winfo_exists():
    #         self.listening_label.destroy()
    #     self.restore_ui_after_mic()


    def _record_and_transcribe(self):

        try:
            print("[DEBUG] Voice recording started...")  # Step 1: recording begins

            duration = 5  # seconds
            samplerate = 16000
            default_input = sd.default.device[0]  # Use default input device

            # Record audio
            audio = sd.rec(int(duration * samplerate),
                        samplerate=samplerate,
                        channels=1,
                        dtype='int16',
                        device=default_input)
            sd.wait()  # Wait until recording finishes
            print("[DEBUG] Voice recording finished. Starting transcription...")  # Step 2

            # Save to temp WAV file
            audio_path = "temp_audio.wav"
            write(audio_path, samplerate, audio)
            

            # Transcribe using faster-whisper
            segments, _ = self.whisper_model.transcribe(audio_path)
            text = " ".join([seg.text for seg in segments]).strip()
            print(f"[DEBUG] Transcription complete: {text}")  # Step 3

            # Update GUI and automatically send to chatbot
            self.root.after(0, self._end_listening_ui)
            self.root.after(100, self._send_transcribed_text, text)

            print("[DEBUG] Voice deactivated — UI reset triggered ✅")  # Step 4

        except Exception as e:
            self.root.after(0, self.exit_recording_mode)
            self.root.after(0, self.display_message, "🤖", f"Mic error: {e}")



    def _send_transcribed_text(self, text):
        if text:
            # Show what user said
            #self.display_message("🎤 You said", text)

            # Insert into input box (optional, can be skipped)
            self.is_voice_mode = True  # ✅ Voice mode ON
            print("Voice mode activated.")
            self.user_input.delete("1.0", tk.END)
            self.user_input.insert("1.0", text)


            # Automatically send the message to chatbot
            self.send_message()
        else:
            self.display_message("🤖", "Didn't catch that — please try again.")
            self.is_voice_mode = False
            print("Voice mode deactivated.")

    # ---------------- Commands Functions ----------------
    def show_time(self):
        now = datetime.now().strftime("%H:%M:%S")
        self.display_message("🤖", f"Current time: {now}")
        self.save_transcript("assistant", f"Current time: {now}")
        # command = "/run time"
        # reply = route_message(command,"")
        # self.display_message("🤖", reply)
        # self.save_transcript("assistant", reply)

    def prompt_open_url(self):
        url = simpledialog.askstring("Open URL", "Enter URL:")
        if url:
            webbrowser.open(url)
            # command = f"/run open_url {url}"
            # reply = route_message(command,"")
            # self.display_message("🤖", reply)
            # self.save_transcript("assistant", reply)
            # print("Testing 3")
            self.display_message("🤖", f"Opened URL: {url}")
            self.save_transcript("assistant", f"Opened URL: {url}")

    def launch_selected_app(self, app_name):
        command = f"/run launch_app {app_name}"
        reply = route_message(command, "")
        self.display_message("🤖", reply)
        self.save_transcript("assistant", reply)


       


    def prompt_find_file(self):
        query = simpledialog.askstring("Find File", "Enter filename or keyword:")
        if not query:
            return

        matches = []
        query_lower = query.lower()

        # --- 1. User files ---
        user_roots = [
            os.path.expanduser("~/Documents"),
            os.path.expanduser("~/Desktop"),
            os.path.expanduser("~/Downloads"),
            os.path.expandvars(r"%UserProfile%\OneDrive\Desktop"),
        ]
        for root in user_roots:
            
            for dirpath, _, filenames in os.walk(root):
                for file in filenames:
                    if query_lower in file.lower():
                        
                        matches.append(os.path.join(dirpath, file))

        # --- 2. Applications (.exe) ---
        app_roots = [
            r"C:\Program Files",
            r"C:\Program Files (x86)",
            r"C:\Windows\System32",
        ]
        for root in app_roots:
           
            for dirpath, _, filenames in os.walk(root):
                for file in filenames:
                    if query_lower in file.lower() and file.endswith(".exe"):
                        
                        matches.append(os.path.join(dirpath, file))

        # --- 3. Display all matches in a temporary popup ---
        if matches:
            reply = "📂 Here are the files found:"
            self.display_message("🤖", reply)
             
            # Display in temporary clickable window
            top = tk.Toplevel(self.root)
            top.title(f"Search results for '{query}'")
            top.geometry("600x400")

            scrollbar = tk.Scrollbar(top)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            listbox = tk.Listbox(top, width=100, yscrollcommand=scrollbar.set)
            listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.config(command=listbox.yview)

            for f in matches:
                listbox.insert(tk.END, f)

            def open_file(event):
                selection = listbox.curselection()
                if selection:
                    file_path = listbox.get(selection[0])
                    try:
                        webbrowser.open(file_path)  # opens with default app
                    except Exception as e:
                        self.display_message("🤖", f"⚠️ Cannot open {file_path}: {e}")

            listbox.bind("<Double-Button-1>", open_file)

        else:
            reply = f"❌ No files found for '{query}'."
            self.display_message("🤖", reply)



    #MEMORY
    def setup_memory_tab(self, notebook):
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Memory")

        # Table
        self.memory_tree = ttk.Treeview(frame, columns=("key", "value", "updated_at"), show="headings")
        self.memory_tree.heading("key", text="Key")
        self.memory_tree.heading("value", text="Value")
        self.memory_tree.heading("updated_at", text="Updated At")
        self.memory_tree.pack(fill="both", expand=True)

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x")

        ttk.Button(btn_frame, text="Add", command=self.add_memory).pack(side="left")
        ttk.Button(btn_frame, text="Edit", command=self.edit_memory).pack(side="left")
        ttk.Button(btn_frame, text="Delete", command=self.delete_memory).pack(side="left")

        self.refresh_memory()

    def refresh_memory(self):
        from memory.db import recall_all
        self.memory_tree.delete(*self.memory_tree.get_children())
        import sqlite3
        from memory.db import DB_PATH
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT key, value, updated_at FROM facts ORDER BY updated_at DESC")
        for k, v, t in cur.fetchall():
            self.memory_tree.insert("", "end", values=(k, v, t))
        conn.close()

    def add_memory(self):
        from memory.db import remember_fact
        k = simpledialog.askstring("Add Memory", "Key:")
        v = simpledialog.askstring("Add Memory", "Value:")
        if k and v:
            remember_fact(k, v)
            self.refresh_memory()

    def edit_memory(self):
        from memory.db import remember_fact
        sel = self.memory_tree.selection()
        if not sel: return
        k, v, _ = self.memory_tree.item(sel[0])["values"]
        new_v = simpledialog.askstring("Edit Memory", f"Value for {k}:", initialvalue=v)
        if new_v:
            remember_fact(k, new_v)
            self.refresh_memory()

    def delete_memory(self):
        from memory.db import delete_fact
        sel = self.memory_tree.selection()
        if not sel: return
        k, _, _ = self.memory_tree.item(sel[0])["values"]
        delete_fact(k)
        self.refresh_memory()

    
    



# ---------------- Run ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ChatbotUI(root)
    root.   mainloop()

    
