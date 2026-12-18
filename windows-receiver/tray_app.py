"""GhostBoard's portable Windows system tray app."""
import ctypes
import secrets
import threading
import winreg
import sys
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from ghostboard_receiver import PORT, local_addresses, serve

APP_NAME = "GhostBoard Receiver"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
stop_event = threading.Event()
pin = f"{secrets.randbelow(1_000_000):06d}"
icon = None

def startup_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{sys.executable}" "{Path(__file__).resolve()}"'

def startup_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return value == startup_command()
    except (FileNotFoundError, OSError):
        return False

def set_startup(_icon, _item):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if startup_enabled():
            try: winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError: pass
        else:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, startup_command())
    icon.update_menu()

def show_info(_icon, _item):
    addresses = local_addresses()
    text = (f"PC address: {', '.join(addresses) if addresses else 'No LAN address found'}\n"
            f"Port: {PORT}\nPIN: {pin}\n\n"
            "Enter these details in GhostBoard → Settings → Connect over Wi-Fi / LAN.\n"
            "Keep this app running and allow it through Windows Firewall on Private networks.")
    ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, 0x40)

def quit_app(_icon, _item):
    stop_event.set()
    icon.stop()

def make_image():
    image = Image.new("RGBA", (64, 64), (22, 33, 62, 255))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((5, 5, 59, 59), radius=14, fill=(123, 104, 238, 255))
    draw.ellipse((20, 16, 44, 40), fill=(255, 255, 255, 255))
    draw.polygon([(24, 34), (40, 53), (36, 35)], fill=(255, 255, 255, 255))
    return image

def run_server():
    try:
        serve(pin, stop_event)
    except OSError as exc:
        ctypes.windll.user32.MessageBoxW(None, f"Could not listen on port {PORT}:\n{exc}", APP_NAME, 0x10)
        if icon: icon.stop()

def main():
    global icon
    threading.Thread(target=run_server, name="GhostBoard-LAN", daemon=True).start()
    menu = pystray.Menu(
        pystray.MenuItem("Show connection details", show_info, default=True),
        pystray.MenuItem("Start with Windows", set_startup, checked=lambda _item: startup_enabled()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", quit_app),
    )
    icon = pystray.Icon("GhostBoard", make_image(), APP_NAME, menu)
    icon.run()
    stop_event.set()

if __name__ == "__main__":
    main()
