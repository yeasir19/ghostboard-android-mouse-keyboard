# GhostBoard

Use your Android phone as a wireless Bluetooth or Wi-Fi/LAN mouse trackpad and keyboard for your PC. Bluetooth connects directly as a standard HID device. Wi-Fi/LAN uses the included lightweight Windows receiver.

Built for the couch, the bed, or anywhere you want to control your PC without reaching for a physical keyboard and mouse.

<p align="center">
  <img src="docs/assets/ghostboard-icon.png" alt="GhostBoard Icon" width="200"/>
</p>

## Screenshots

| Keyboard + Trackpad | Full Keyboard |
|---|---|
| ![Trackpad View](docs/assets/screenshot-trackpad.jpg) | ![Keyboard View](docs/assets/screenshot-keyboard.jpg) |

## Features

- **Bluetooth HID** — Connects directly to your PC as a standard keyboard and mouse. No companion app or server needed on the PC.
- **Wi-Fi / LAN (Windows)** — Send mouse and keyboard input over your local network through the included Windows receiver. Both devices must be on the same network.
- **Trackpad** — Single finger drag to move the mouse. Tap to left-click. Two-finger tap to right-click. Two-finger drag to scroll.
- **Compact Keyboard** — Full QWERTY layout with numbers, symbols, modifiers (Shift, Ctrl, Alt, Win), arrow keys, Esc, Tab, Enter, Backspace, and Delete.
- **Dedicated Mouse Buttons** — Left and right click buttons at the bottom of the trackpad. Hold left click and drag on the trackpad to move windows.
- **Click-and-Drag** — Button state is preserved during mouse movement, so dragging windows and selecting text works properly.
- **Fullscreen Keyboard** — Toggle button to expand the keyboard to full screen for easier typing, then switch back to split view.
- **Sticky Modifiers** — Tap Ctrl, then tap a key for combos like Ctrl+C. Tap Win alone to open the Start menu.
- **Auto-Reconnect** — Remembers your last connected device and reconnects automatically when you reopen the app.
- **Dark Theme** — Easy on the eyes for use in low-light environments.
- **Idle Wake-Up** — Sends a wake-up pulse after inactivity so the first input after idle isn't delayed by Bluetooth sniff mode.
- **Optimized Input** — Mouse reports are throttled and sent on a dedicated background thread to minimize lag and keep the UI responsive.

## Requirements

- Android 9+ (API 28) — required for the Bluetooth HID Device API
- A PC with Bluetooth that supports HID input devices (most do)
- For Wi-Fi/LAN: Windows 10/11 PC; use the standalone receiver EXE

## Setup

### Wi-Fi / LAN on Windows

1. Copy and open [GhostBoardReceiver.exe](release/GhostBoardReceiver.exe) on the PC. It runs from the tray without installing Python.
2. Open its tray menu → **Show connection details** to see the PC's local IP and six-digit PIN.
3. In GhostBoard, open Settings → **Connect over Wi-Fi / LAN** and enter the IP and PIN.

Use the tray menu's **Start with Windows** option to launch it automatically after sign-in. See [windows-receiver/README.md](windows-receiver/README.md) for details and build instructions.

### Bluetooth

1. **Install the APK** — Copy [GhostBoard-debug.apk](release/GhostBoard-debug.apk) to your phone and install it. Android may ask you to allow installs from that file manager.

   Or build it yourself:
   ```
   git clone https://github.com/ToxicOrca/ghostboard-android-bluetooth-mouse-keyboard.git
   cd ghostboard-android-bluetooth-mouse-keyboard
   ./gradlew assembleDebug
   ```
   The APK will be at `app/build/outputs/apk/debug/app-debug.apk`.

2. **Pair your phone with your PC:**
   - Open GhostBoard on your phone
   - Tap **Connect** > **Make Discoverable**
   - On your PC, go to Bluetooth settings and add a new device
   - Select your phone and pair

3. **Use it** — Once connected, the trackpad and keyboard are live. Minimize the app and reopen anytime — it auto-reconnects.

## How It Works

GhostBoard uses Android's [BluetoothHidDevice](https://developer.android.com/reference/android/bluetooth/BluetoothHidDevice) API to register your phone as a Bluetooth HID (Human Interface Device) combo device. It presents standard HID report descriptors for a keyboard and mouse, so the PC sees it as a regular input device — no special drivers or software needed.

## Project Structure

```text
app/                  Android app module (Kotlin source, resources, manifest)
windows-receiver/     Windows tray receiver source and EXE build script
docs/assets/          App icon and README screenshots
release/              Ready-to-install APK and standalone Windows EXE
```

Gradle writes its APK to `app/build/outputs/apk/debug/app-debug.apk`; the copy in `release/` is provided for easier access.

## Credits

- **App Icon** — Created by [OpenAI ChatGPT](https://chatgpt.com) (image generation)
- **Code** — Built with [Claude Code](https://claude.ai/code) by Anthropic

## License

MIT License — see [LICENSE](LICENSE) for details.
