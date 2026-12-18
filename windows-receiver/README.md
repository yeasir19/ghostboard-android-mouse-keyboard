# GhostBoard Windows LAN receiver

The receiver lets the Android app send mouse and keyboard input over the same Wi-Fi/LAN. A portable, one-file tray EXE runs without installing Python on the target PC.

## Build the portable EXE

On a Windows build machine with Python 3.13 installed, run `build_exe.ps1` from this folder. The output is `../release/GhostBoardReceiver.exe`. The script creates a local build environment and bundles its dependencies into the executable.

## Use the EXE

1. Copy `release/GhostBoardReceiver.exe` to the PC and open it. It runs in the system tray.
2. Open the tray menu and select **Show connection details** to see the PC's LAN IP and six-digit PIN.
3. In GhostBoard, open Settings → **Connect over Wi-Fi / LAN** and enter those details.
4. Use **Start with Windows** in the tray menu to enable or disable automatic startup after sign-in.

On first run, allow the app through Windows Firewall on **Private networks** if Windows asks. Both devices must be on the same local network. The receiver listens on TCP port `45831`; its PIN changes each time it starts. The connection is intended for a trusted home LAN; input data is not encrypted.
