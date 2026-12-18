"""GhostBoard Windows LAN input receiver. Uses only the Python standard library."""
import ctypes
import json
import secrets
import socket
import string
import threading
from ctypes import wintypes

PORT = 45831
INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
MOUSEEVENTF_MOVE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0001, 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_WHEEL = 0x0800
KEYEVENTF_KEYUP = 0x0002
ULONG_PTR = wintypes.WPARAM

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]
class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]
class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", INPUT_UNION)]

def send(*items):
    arr = (INPUT * len(items))(*items)
    if ctypes.windll.user32.SendInput(len(arr), arr, ctypes.sizeof(INPUT)) != len(arr):
        raise OSError("Windows rejected input; try running the receiver at the same privilege level as the target app.")

def mouse(flags, dx=0, dy=0, data=0):
    send(INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx, dy, data, flags, 0, 0)))

def key(vk, up=False):
    send(INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP if up else 0, 0, 0)))

# USB HID usage IDs used by CompactKeyboardView, mapped to Windows virtual keys.
VK = {**{0x04+i: ord(c) for i, c in enumerate(string.ascii_uppercase)},
      **{0x1E+i: ord(str((i+1) % 10)) for i in range(10)},
      0x28:0x0D, 0x29:0x1B, 0x2A:0x08, 0x2B:0x09, 0x2C:0x20,
      0x2D:0xBD, 0x2E:0xBB, 0x2F:0xDB, 0x30:0xDD, 0x33:0xBA, 0x34:0xDE,
      0x35:0xC0, 0x36:0xBC, 0x37:0xBE, 0x38:0xBF, 0x4C:0x2E,
      0x4F:0x27, 0x50:0x25, 0x51:0x28, 0x52:0x26}
MOD_VK = {1:0x11, 2:0x10, 4:0x12, 8:0x5B}
held_keys = set()

def release_all():
    for vk in tuple(held_keys):
        key(vk, True)
    held_keys.clear()

def handle(event):
    kind = event.get("type")
    if kind == "mouse_move": mouse(MOUSEEVENTF_MOVE, int(event["dx"]), int(event["dy"]))
    elif kind == "scroll": mouse(MOUSEEVENTF_WHEEL, data=(int(event["amount"]) * 120) & 0xFFFFFFFF)
    elif kind == "mouse_button":
        button = int(event["button"]); pressed = bool(event["pressed"])
        flags = {(1, True):MOUSEEVENTF_LEFTDOWN, (1, False):MOUSEEVENTF_LEFTUP,
                 (2, True):MOUSEEVENTF_RIGHTDOWN, (2, False):MOUSEEVENTF_RIGHTUP}.get((button, pressed))
        if flags: mouse(flags)
    elif kind == "mouse_click":
        button = int(event["button"])
        flags = (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP) if button == 1 else (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
        mouse(flags[0]); mouse(flags[1])
    elif kind in ("key_press", "key_down"):
        code, modifiers = int(event["key"]), int(event.get("modifier", 0))
        target = VK.get(code)
        if target is None: return
        mods = [vk for bit, vk in MOD_VK.items() if modifiers & bit]
        for vk in mods: key(vk)
        if kind == "key_down":
            key(target); held_keys.add(target)
        else:
            key(target); key(target, True)
        for vk in reversed(mods): key(vk, True)
    elif kind == "key_up": release_all()

def local_addresses():
    return sorted({a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
                   if not a[4][0].startswith("127.")})

def serve(pin, stop_event=None, on_error=print, on_client=None):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server.bind(("0.0.0.0", PORT)); server.listen(5); server.settimeout(1)
    except OSError:
        server.close()
        raise
    try:
        while stop_event is None or not stop_event.is_set():
            try: conn, address = server.accept()
            except socket.timeout: continue
            except OSError:
                if stop_event is not None and stop_event.is_set(): break
                raise
            threading.Thread(target=serve_client, args=(conn, address, pin, on_error, on_client), daemon=True).start()
    finally:
        server.close()

def serve_client(conn, address, pin, on_error=print, on_client=None):
    registered = False
    try:
        stream = conn.makefile("r", encoding="utf-8")
        first = json.loads(stream.readline())
        if first.get("type") != "auth" or not secrets.compare_digest(str(first.get("pin", "")), pin):
            conn.sendall(b'{"ok":false}\n'); return
        conn.sendall(b'{"ok":true}\n')
        registered = True
        if on_client: on_client(True)
        for line in stream:
            try: handle(json.loads(line))
            except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc: on_error(f"Ignored invalid event: {exc}")
    except (ConnectionError, OSError, json.JSONDecodeError) as exc:
        on_error(f"Client disconnected: {exc}")
    finally:
        if registered and on_client: on_client(False)
        release_all(); conn.close()

def main():
    pin = f"{secrets.randbelow(1_000_000):06d}"
    print(f"GhostBoard receiver listening on port {PORT}")
    print(f"This PC addresses: {', '.join(local_addresses())}")
    print(f"Connection PIN: {pin}")
    print("Keep this window open. Press Ctrl+C to stop.")
    serve(pin)

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: print("\nGhostBoard receiver stopped.")
