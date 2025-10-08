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

BG_COLOR = "#F5F5F5"
BOT_COLOR = "#DCF8C6"
USER_COLOR = "#AED6F1"
HEADER_COLOR = "#128C7E"
TEXT_COLOR = "#000000"

# ---------------- GUI ----------------
class ChatbotUI:
    def __init__(self, root):

        self.root = root
        self.root.title("AI Chatbot")

        self.whisper_model = WhisperModel("base")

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

        # SIDEBAR
        self.sidebar_frame = tk.Frame(root, width=150, bg="#f0f0f0")
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        tk.Label(self.sidebar_frame, text="Commands", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=5)

        # Time button
        tk.Button(self.sidebar_frame, text="Time", command=self.show_time).pack(fill=tk.X, pady=2)

        # Open URL button
        tk.Button(self.sidebar_frame, text="Open URL", command=self.prompt_open_url).pack(fill=tk.X, pady=2)

        # Launch App dropdown + button
        apps = ["notepad", "calc", "mspaint"]
        self.launch_app_var = tk.StringVar()
        self.launch_app_var.set(apps[0])
        tk.OptionMenu(self.sidebar_frame, self.launch_app_var, *apps).pack(fill=tk.X, pady=2)
        tk.Button(self.sidebar_frame, text="Launch App", command=self.launch_selected_app).pack(fill=tk.X, pady=2)

        # Find File button
        tk.Button(self.sidebar_frame, text="Find File", command=self.prompt_find_file).pack(fill=tk.X, pady=2)



        self.status_frame = tk.Frame(root, height=20)
        self.status_frame.pack(fill=tk.X)
        self.status_indicator = tk.Canvas(self.status_frame, width=20, height=20)
        self.status_indicator.pack(side=tk.RIGHT, padx=10, pady=2)
        self.update_status("green")  # Default: all OK


        # Chat display
        self.chat_display = scrolledtext.ScrolledText(root, state='disabled')
        self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # self.chat_display = scrolledtext.ScrolledText(root, state='disabled')
        # self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Input box
        self.user_input = tk.Entry(root)
        self.user_input.pack(padx=10, pady=5, fill=tk.X)
        self.user_input.bind("<Return>", self.send_message) 

        # Button frame (Send + Mic together)
        btn_frame = tk.Frame(root)
        btn_frame.pack(padx=10, pady=5)

        # Send button
        send_btn = tk.Button(btn_frame, text="Send", command=self.send_message)
        send_btn.pack(side=tk.LEFT, padx=5)

        # 🔴 Added Mic Button
        mic_btn = tk.Button(btn_frame, text="🎤 Mic", command=self.mic_input)
        mic_btn.pack(side=tk.LEFT, padx=5)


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
        self.chat_display.config(state='normal')
        self.chat_display.insert(tk.END, f"{sender}: {message}\n")
        self.chat_display.config(state='disabled')
        self.chat_display.see(tk.END)

    # def insert_message(self, msg, sender="bot"):
    #     self.chat_area.config(state="normal")
    #     if sender == "user":
    #         self.chat_area.insert(tk.END, f"You: {msg}\n", "user")
    #     else:
    #         self.chat_area.insert(tk.END, f"Bot: {msg}\n", "bot")
    #     self.chat_area.config(state="disabled")
    #     self.chat_area.see(tk.END)

    #     self.chat_area.tag_config("user", foreground="blue")
    #     self.chat_area.tag_config("bot", foreground="green")

    def save_transcript(self, role, content):
    #Append a message to the session transcript JSONL file.
        entry = {"role": role, "content": content, "timestamp": datetime.now().isoformat()}
        try:
            with open(self.transcript_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            logger.error(f"Failed to save transcript: {e}")

    

    def send_message(self, event=None):
        user_msg = self.user_input.get().strip()
        if not user_msg:
            return

        # Display user message in GUI
        #self.insert_message(user_msg, "user")
        self.display_message("You", user_msg)
        self.save_transcript("user", user_msg)
        self.user_input.delete(0, tk.END)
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


        

    # 🔴 New Mic Button Function (Placeholder for now)
    def mic_input(self):
        print(1)
        self.display_message("🤖", "🎙️ Listening... Speak now (for 5 seconds)")
        print("Listening...")
        threading.Thread(target=self._record_and_transcribe, daemon=True).start()


    def _record_and_transcribe(self):
        try : 
            default_input = sd.default.device[0]  # [input, output]
    # Record audio from mic (5 seconds, 16kHz, mono)
            duration = 5  # seconds
            samplerate = 16000
            audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16', device=default_input)
            sd.wait()  # Wait until recording finishes
            print("Recording complete.")

            # Save to temporary WAV file
            audio_path = "temp_audio.wav"
            print(2, audio_path)
            write(audio_path, samplerate, audio)
            print(3)
            

            # Load Whisper model (base = fast + good accuracy)
            model = WhisperModel("base")
            segments, info = self.whisper_model.transcribe(audio_path)
            print(4)
            text = " ".join([segment.text for segment in segments]).strip()
            print(5, text)

            # # Transcribe
            # result = model.transcribe(audio_path)
            # print(6, result["text"])
            # text = result["text"].strip()

            if text:
                print("Transcription:", text)
                self.display_message("🎤 You said", text)
                self.user_input.delete(0, tk.END)
                self.user_input.insert(0, text)
            else:
                print("No speech detected.")
                self.display_message("🤖", "Didn't catch that — please try again.")

        except Exception as e:
            self.display_message("🤖", f"Mic error: {e}")
        
    def _update_after_transcribe(self, text):
        if text:
            self.display_message("🎤 You said", text)
            self.user_input.delete(0, tk.END)
            self.user_input.insert(0, text)
        else:
            self.display_message("🤖", "Didn't catch that — please try again.")

        
            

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

    def launch_selected_app(self):
        app_name = self.launch_app_var.get()
        # command = f"/run {app_name}"
        command = f"/run launch_app {app_name}"
        reply = route_message(command,"")
        self.display_message("🤖", reply)
        self.save_transcript("assistant", reply)


        # try:
        #     subprocess.Popen(app_name)
        #     self.display_message("🤖", f"Launched app: {app_name}")
        #     self.save_transcript("assistant", f"Launched app: {app_name}")
        # except Exception as e:
        #     self.display_message("🤖", f"Failed to launch {app_name}: {e}")
        #     self.save_transcript("assistant", f"Failed to launch {app_name}: {e}")


    # def prompt_find_file(self):


    #     query = simpledialog.askstring("Find File", "Enter filename or keyword:")
    #     if not query:
    #         return

    #     matches = []
    #     query_lower = query.lower()

    #     # --- 1. User files ---
    #     user_roots = [
    #         os.path.expanduser("~/Documents"),
    #         os.path.expanduser("~/Desktop"),
    #         os.path.expanduser("~/Downloads"),
    #     ]

    #     for root in user_roots:
    #         for dirpath, _, filenames in os.walk(root):
    #             for file in filenames:
    #                 if query_lower in file.lower():
    #                     matches.append(os.path.join(dirpath, file))
    #                     if len(matches) >= 5:
    #                         break
    #             if len(matches) >= 5:
    #                 break
    #         if len(matches) >= 5:
    #             break

    #     # --- 2. Applications (.exe) ---
    #     if not matches:  # only search apps if no user file found
    #         app_roots = [
    #             r"C:\Program Files",
    #             r"C:\Program Files (x86)",
    #             r"C:\Windows\System32",
    #         ]
    #         for root in app_roots:
    #             for dirpath, _, filenames in os.walk(root):
    #                 for file in filenames:
    #                     if query_lower in file.lower() and file.endswith(".exe"):
    #                         matches.append(os.path.join(dirpath, file))
    #                         if len(matches) >= 5:
    #                             break
    #                 if len(matches) >= 5:
    #                     break
    #             if len(matches) >= 5:
    #                 break

    #     # --- Output ---
    #     if matches:
    #         reply = "📂 Found files:\n" + "\n".join(matches[:5])
    #     else:
    #         reply = f"❌ No files found for '{query}'."

    #     self.display_message("🤖", reply)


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






        # query = simpledialog.askstring("Find File", "Enter filename or keyword:")
        # if query:
        #     search_roots = ["C:/Users", "D:/", os.getcwd()]  # 👈 customize your local search roots
        #     matches = []
        #     for root in search_roots:
        #         matches.extend(glob.glob(os.path.join(root, f"**/*{query}*"), recursive=True))

        #     if matches:
        #         reply = "📂 Found files:\n" + "\n".join(matches[:5])  # show top 5
        #     else:
        #         reply = "❌ No files found."



        # if query:
        #     matches = glob.glob(f"**/*{query}*", recursive=True)
        #     if matches:
        #         reply = "Found files:\n" + "\n".join(matches[:10])  # show top 10
        #     else:
        #         reply = "No files found."
            
            # self.display_message("🤖", reply)
            # self.save_transcript("assistant", reply)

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

    # def delete_memory(key):
    #     conn = sqlite3.connect(DB_PATH)
    #     cursor = conn.cursor()

    #     if key == "all":
    #         cursor.execute("DELETE FROM memory")
    #         conn.commit()
    #         conn.close()
    #         return "🗑️ All memory cleared."
    #     else:
    #         cursor.execute("DELETE FROM memory WHERE key = ?", (key,))
    #         conn.commit()
    #         conn.close()
    #         return f"🗑️ Memory for '{key}' deleted."   

    # def display_memory_card(self, payload):
    #     frame = tk.Frame(self.chat_display, bg="#f9f9f9", bd=1, relief="solid", padx=5, pady=5)
        
    #     if payload["type"] == "memory_item":
    #         k, v, t = payload["data"]
    #         tk.Label(frame, text=f"{k}: {v}", font=("Arial", 11, "bold"), anchor="w").pack(fill="x")
    #         tk.Label(frame, text=f"Updated: {t}", font=("Arial", 9), fg="gray", anchor="w").pack(fill="x")

    #     elif payload["type"] == "memory_list":
    #         for k, v, t in payload["data"]:
    #             row = tk.Frame(frame, bg="#f9f9f9")
    #             tk.Label(row, text=k, font=("Arial", 11, "bold"), width=15, anchor="w").pack(side="left")
    #             tk.Label(row, text=v, font=("Arial", 11), anchor="w").pack(side="left", expand=True, fill="x")
    #             tk.Label(row, text=t.split("T")[0], font=("Arial", 9), fg="gray", anchor="e").pack(side="right")
    #             row.pack(fill="x", pady=2)


        # # Insert the frame into chat_display
        # self.chat_display.window_create(tk.END, window=frame)
        # self.chat_display.insert(tk.END, "\n")  # spacing

    



# ---------------- Run ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ChatbotUI(root)
    root.   mainloop()

    
