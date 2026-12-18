"""GhostBoard LAN receiver dashboard and Windows system tray app."""
import secrets
import subprocess
import sys
import threading
import tkinter as tk
import winreg
from pathlib import Path

import pystray
from PIL import Image, ImageTk

from ghostboard_receiver import PORT, local_addresses, serve

APP_NAME = "GhostBoard Receiver"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
BG = "#10172A"
CARD = "#1B2540"
CARD_ALT = "#222F50"
ACCENT = "#8B7CFF"
ACCENT_HOVER = "#7564F5"
TEXT = "#F4F5FB"
MUTED = "#A6AEC8"
GREEN = "#4DD4A2"
ERROR = "#FF718B"

stop_event = threading.Event()
client_lock = threading.Lock()
client_count = 0
server_status = "Starting receiver..."
pin = f"{secrets.randbelow(1_000_000):06d}"
root = None
icon = None
ip_var = None
status_var = None
status_detail_var = None
startup_var = None

def bundle_path(relative_path):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path

def startup_command():
    if getattr(sys, "frozen", False):
        parts = [sys.executable, "--background"]
    else:
        parts = [sys.executable, str(Path(__file__).resolve()), "--background"]
    return subprocess.list2cmdline(parts)

def startup_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return bool(value)
    except (FileNotFoundError, OSError):
        return False

def set_startup_enabled(enabled):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try: winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError: pass

def migrate_startup_entry():
    """Point an existing GhostBoard startup entry at the currently opened version."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
        if value and value != startup_command():
            set_startup_enabled(True)
    except (FileNotFoundError, OSError):
        pass

def tray_toggle_startup(_icon, _item):
    try:
        set_startup_enabled(not startup_enabled())
        if root: root.after(0, sync_startup)
        icon.update_menu()
    except OSError as exc:
        if root: root.after(0, lambda error=exc: show_error(f"Could not update Windows startup: {error}"))

def sync_startup():
    if startup_var is not None:
        startup_var.set(startup_enabled())
    if icon is not None:
        icon.update_menu()

def show_error(message):
    from tkinter import messagebox
    messagebox.showerror(APP_NAME, message, parent=root)

def copy_text(value, label):
    root.clipboard_clear()
    root.clipboard_append(value)
    root.update_idletasks()
    status_detail_var.set(f"{label} copied to clipboard")
    root.after(2200, update_status)

def copy_address():
    addresses = local_addresses()
    if addresses: copy_text(addresses[0], "IP address")
    else: show_error("No local network address was found. Connect this PC to Wi-Fi or Ethernet first.")

def copy_pin():
    copy_text(pin, "PIN")

def copy_all():
    addresses = local_addresses()
    if not addresses:
        show_error("No local network address was found. Connect this PC to Wi-Fi or Ethernet first.")
        return
    copy_text(f"IP: {addresses[0]}\nPort: {PORT}\nPIN: {pin}", "Connection details")

def refresh_addresses():
    addresses = local_addresses()
    ip_var.set(",  ".join(addresses) if addresses else "No Wi-Fi or Ethernet address found")
    root.after(5000, refresh_addresses)

def update_status():
    global client_count
    if not root: return
    if server_status.startswith("Error"):
        status_var.set("Receiver needs attention")
        status_detail_var.set(server_status)
        status_color = ERROR
    else:
        with client_lock:
            active = client_count
        if active:
            status_var.set("Phone connected")
            status_detail_var.set("GhostBoard is ready to send mouse and keyboard input.")
            status_color = GREEN
        else:
            status_var.set("Waiting for phone")
            status_detail_var.set(f"Listening on TCP port {PORT}")
            status_color = ACCENT
    status_dot.configure(fg=status_color)
    root.after(1000, update_status)

def card(parent, **kwargs):
    return tk.Frame(parent, bg=CARD, bd=0, highlightthickness=1, highlightbackground="#2A3658", **kwargs)

def make_button(parent, text, command, primary=False, width=None):
    return tk.Button(
        parent, text=text, command=command, width=width, cursor="hand2",
        bg=ACCENT if primary else CARD_ALT, fg=TEXT,
        activebackground=ACCENT_HOVER if primary else "#2D3B61",
        activeforeground=TEXT, relief="flat", bd=0,
        font=("Segoe UI", 9, "bold" if primary else "normal"),
        padx=13, pady=9, highlightthickness=0,
    )

def open_dashboard(_icon=None, _item=None):
    if not root: return
    root.after(0, lambda: (root.deiconify(), root.lift(), root.focus_force()))

def hide_dashboard():
    root.withdraw()

def quit_app(_icon=None, _item=None):
    stop_event.set()
    if icon: icon.stop()
    if root: root.after(0, root.destroy)

def on_client(connected):
    global client_count
    with client_lock:
        client_count = max(0, client_count + (1 if connected else -1))

def run_server():
    global server_status
    server_status = f"Listening on TCP port {PORT}"
    try:
        serve(pin, stop_event, on_client=on_client)
    except OSError as exc:
        server_status = f"Error: Could not listen on port {PORT}: {exc}"

def build_dashboard():
    global root, ip_var, status_var, status_detail_var, startup_var, status_dot
    root = tk.Tk()
    root.title(APP_NAME)
    root.configure(bg=BG)
    root.geometry("560x585")
    root.minsize(520, 560)
    root.resizable(False, False)
    try: root.iconbitmap(str(bundle_path("assets/ghostboard.ico")))
    except tk.TclError: pass
    root.protocol("WM_DELETE_WINDOW", hide_dashboard)

    outer = tk.Frame(root, bg=BG)
    outer.pack(fill="both", expand=True, padx=25, pady=22)

    header = tk.Frame(outer, bg=BG)
    header.pack(fill="x", pady=(0, 17))
    logo_image = Image.open(bundle_path("assets/ghostboard.ico")).convert("RGBA")
    logo_image.thumbnail((44, 44), Image.Resampling.LANCZOS)
    root.ghostboard_logo = ImageTk.PhotoImage(logo_image)
    logo = tk.Label(header, image=root.ghostboard_logo, bg=BG, bd=0)
    logo.pack(side="left", padx=(0, 12))
    title_block = tk.Frame(header, bg=BG)
    title_block.pack(side="left", fill="x")
    tk.Label(title_block, text="GhostBoard", bg=BG, fg=TEXT,
             font=("Segoe UI", 19, "bold")).pack(anchor="w")
    tk.Label(title_block, text="Windows LAN receiver", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 1))
    tk.Label(header, text="●  LOCAL NETWORK", bg=BG, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(side="right", anchor="n", pady=8)

    status_card = card(outer)
    status_card.pack(fill="x", pady=(0, 14))
    status_inner = tk.Frame(status_card, bg=CARD)
    status_inner.pack(fill="x", padx=17, pady=14)
    status_dot = tk.Label(status_inner, text="●", bg=CARD, fg=ACCENT,
                          font=("Segoe UI", 19, "bold"))
    status_dot.pack(side="left", padx=(0, 12))
    status_words = tk.Frame(status_inner, bg=CARD)
    status_words.pack(side="left", fill="x", expand=True)
    status_var = tk.StringVar(value="Starting receiver...")
    status_detail_var = tk.StringVar(value=f"Listening on TCP port {PORT}")
    tk.Label(status_words, textvariable=status_var, bg=CARD, fg=TEXT,
             font=("Segoe UI", 11, "bold")).pack(anchor="w")
    tk.Label(status_words, textvariable=status_detail_var, bg=CARD, fg=MUTED,
             font=("Segoe UI", 9), wraplength=390, justify="left").pack(anchor="w", pady=(3, 0))

    details = card(outer)
    details.pack(fill="x", pady=(0, 14))
    tk.Label(details, text="CONNECTION DETAILS", bg=CARD, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=17, pady=(14, 10))
    fields = tk.Frame(details, bg=CARD)
    fields.pack(fill="x", padx=17)
    ip_var = tk.StringVar(value="Finding local network address...")
    rows = [("PC ADDRESS", ip_var), ("PORT", tk.StringVar(value=str(PORT))), ("PAIRING PIN", tk.StringVar(value=pin))]
    for index, (label, variable) in enumerate(rows):
        row = tk.Frame(fields, bg=CARD)
        row.pack(fill="x", pady=(0, 10 if index < len(rows)-1 else 4))
        tk.Label(row, text=label, width=12, anchor="w", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Label(row, textvariable=variable, anchor="w", bg=CARD, fg=TEXT,
                 font=("Segoe UI", 10, "bold" if label != "PC ADDRESS" else "normal")).pack(side="left", fill="x", expand=True)
        if label == "PC ADDRESS": make_button(row, "Copy IP", copy_address).pack(side="right")
        elif label == "PAIRING PIN": make_button(row, "Copy PIN", copy_pin, primary=True).pack(side="right")
    tk.Frame(details, bg="#2A3658", height=1).pack(fill="x", padx=17, pady=(4, 12))
    make_button(details, "Copy all connection details", copy_all, primary=True).pack(fill="x", padx=17, pady=(0, 15))

    options = card(outer)
    options.pack(fill="x", pady=(0, 14))
    startup_var = tk.BooleanVar(value=startup_enabled())
    startup_check = tk.Checkbutton(
        options, text="Start GhostBoard when I sign in to Windows", variable=startup_var,
        command=lambda: toggle_startup_from_window(), bg=CARD, fg=TEXT,
        activebackground=CARD, activeforeground=TEXT, selectcolor=CARD_ALT,
        font=("Segoe UI", 9), padx=16, pady=12, anchor="w", cursor="hand2",
    )
    startup_check.pack(fill="x")

    tk.Label(outer, text="Keep this PC and your phone on the same Wi-Fi or local network.",
             bg=BG, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 13))
    footer = tk.Frame(outer, bg=BG)
    footer.pack(fill="x")
    tk.Label(footer, text="GhostBoard Receiver  •  Port 45831", bg=BG, fg="#737F9F",
             font=("Segoe UI", 8)).pack(side="left")
    make_button(footer, "Hide to tray", hide_dashboard).pack(side="right")

    refresh_addresses()
    update_status()
    return root

def toggle_startup_from_window():
    try:
        set_startup_enabled(startup_var.get())
        if icon: icon.update_menu()
    except OSError as exc:
        startup_var.set(startup_enabled())
        show_error(f"Could not update Windows startup:\n{exc}")

def make_tray_image():
    return Image.open(bundle_path("assets/ghostboard.ico")).convert("RGBA").resize((64, 64))

def main():
    global icon
    migrate_startup_entry()
    server_thread = threading.Thread(target=run_server, name="GhostBoard-LAN", daemon=True)
    server_thread.start()
    build_dashboard()
    menu = pystray.Menu(
        pystray.MenuItem("Open GhostBoard", open_dashboard, default=True),
        pystray.MenuItem("Start with Windows", tray_toggle_startup,
                         checked=lambda _item: startup_enabled()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", quit_app),
    )
    icon = pystray.Icon("GhostBoard", make_tray_image(), APP_NAME, menu)
    icon.run_detached()
    if "--background" in sys.argv: root.withdraw()
    root.mainloop()
    stop_event.set()
    if icon: icon.stop()

if __name__ == "__main__":
    main()
