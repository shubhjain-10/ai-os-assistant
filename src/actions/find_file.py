import os
from typing import List
import tkinter as tk
from tkinter import Toplevel, Listbox, Scrollbar
import webbrowser


# # Add more search locations if needed
# SEARCH_ROOTS = [
#     "C:/Users/harsh/Documents",
#     "C:/Users/harsh/Desktop"
# ]

# def find_file(query: str) -> str:
#     print("Testing 1")
#     """Search for files containing query in SEARCH_ROOTS."""
#     results = []
#     try:
#         print("Testing 2")
#         query_lower = query.lower()
#         for root in SEARCH_ROOTS:
#             print("Testing 3")
#             for dirpath, _, filenames in os.walk(root):
#                 print("Testing 4")
#                 for file in filenames:
#                     print("Testing 5")
#                     if query_lower in file.lower():
#                         print("Testing 6")
#                         results.append(os.path.join(dirpath, file))
#                         if len(results) >= 5:  # limit results
#                             break
#                 if len(results) >= 5:
#                     break
#             if len(results) >= 5:
#                 break

#         if not results:
#             return f"🔍 No files found for '{query}'."

#         return "🔍 Found files:\n" + "\n".join(results)

#     except Exception as e:
#         return f"⚠️ File search error: {e}"



# Add more search locations if needed
USER_ROOTS = [
    os.path.expanduser("~/Documents"),
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Downloads"),
    os.path.expandvars(r"%UserProfile%\OneDrive\Desktop"),
]

APP_ROOTS = [
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Windows\System32",
]

# # def open_file(path: str):
# #     """Open a file using the default associated application."""
# #     try:
# #         os.startfile(path)
# #     except Exception as e:
# #         print(f"⚠️ Could not open {path}: {e}")


# def find_file(query: str, root_window=None, display_callback=None) -> str:
#     """
#     Search for files containing the query and show a clickable popup if found.
#     Works standalone or inside the Chatbot GUI.
#     """
#     matches = []
#     query_lower = query.lower()

#     # --- 1. Search user files ---
#     for root in USER_ROOTS:
#         print("1")
#         for dirpath, _, filenames in os.walk(root):
#             print("2")
#             for file in filenames:
#                 print("3", file)
#                 if query_lower in file.lower():
#                     print("4")
#                     matches.append(os.path.join(dirpath, file))

#     # --- 2. Search apps (.exe) ---
#     if not matches:
#         for root in APP_ROOTS:
#             for dirpath, _, filenames in os.walk(root):
#                 for file in filenames:
#                     if query_lower in file.lower() and file.endswith(".exe"):
#                         matches.append(os.path.join(dirpath, file))

#     # --- 3. Handle no matches ---
#     if not matches:
#         msg = f"❌ No files found for '{query}'."
#         if display_callback:
#             display_callback("🤖", msg)
#         return msg

#     # --- 4. Popup GUI ---
#     if root_window:
#         print("testing 4")
#         popup = Toplevel(root_window)
#         popup.title(f"Search results for '{query}'")
#         popup.geometry("600x400")

#         tk.Label(popup, text=f"📂 Files found for '{query}':").pack(pady=5)

#         scrollbar = Scrollbar(popup)
#         scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

#         listbox = Listbox(popup, yscrollcommand=scrollbar.set, width=100)
#         listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
#         scrollbar.config(command=listbox.yview)

#         for f in matches:
#             print("testing 5")
#             listbox.insert(tk.END, f)

#         def open_selected(event):
#             print("testing 6")
#             selection = listbox.curselection()
#             if selection:
#                 print("testing 7")
#                 file_path = listbox.get(selection[0])
#                 try:
#                     webbrowser.open(file_path)
#                 except Exception as e:
#                     if display_callback:
#                         display_callback("🤖", f"⚠️ Cannot open {file_path}: {e}")

#         listbox.bind("<Double-Button-1>", open_selected)
#         print("testing 8")

#         msg = f"📂 Found {len(matches)} file(s) for '{query}'. See the popup window."
#         if display_callback:
#             display_callback("🤖", "📂 Here are the files found:")
#         return msg



def find_file(query: str, root_window=None, display_callback=None) -> str:
    


    matches = []
    if not query:
        return "⚠️ Empty query."

    q = query.lower().strip()
    # Search user folders
    for root in USER_ROOTS:
        
        try:
            for dirpath, _, filenames in os.walk(root):
                
                for file in filenames:
                   
                    if q in file.lower():
                        
                        matches.append(os.path.join(dirpath, file))
        except Exception as e:
            print(f"Skipping root {root}: {e}")

    # If none, search app folders (only .exe)

    for root in APP_ROOTS:
        
        try:
            for dirpath, _, filenames in os.walk(root):
                for file in filenames:
                    if q in file.lower() and file.lower().endswith(".exe"):
                        
                        matches.append(os.path.join(dirpath, file))
        except Exception as e:
            print(f"Skipping app root {root}: {e}")

    # No matches
    if not matches:
        msg = f"❌ No files found for '{query}'."
        if display_callback:
            display_callback("🤖", msg)
        return msg

    # If GUI root provided, show popup
    if root_window:
        popup = Toplevel(root_window)
        popup.title(f"Search results for '{query}'")
        popup.geometry("700x450")
        popup.lift()
        popup.attributes("-topmost", True)

        tk.Label(popup, text=f"📂 Files found for '{query}':").pack(pady=5)

        scrollbar = Scrollbar(popup)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        listbox = Listbox(popup, yscrollcommand=scrollbar.set, width=120)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.config(command=listbox.yview)

        for path in matches:
            listbox.insert(tk.END, path)

        def open_selected(event):
            sel = listbox.curselection()
            if not sel:
                return
            path = listbox.get(sel[0])
            try:
                webbrowser.open(path)
            except Exception as e:
                if display_callback:
                    display_callback("🤖", f"⚠️ Cannot open {path}: {e}")

        listbox.bind("<Double-Button-1>", open_selected)

        if display_callback:
            display_callback("🤖", "📂 Here are the files found:")
        return f"📂 Found {len(matches)} file(s) for '{query}'. See the popup window."

    # CLI fallback / no GUI root passed: return a textual list
    return "📂 Found files:\n" + "\n".join(matches)
