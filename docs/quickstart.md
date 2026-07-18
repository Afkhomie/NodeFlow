# Quick start

## Prerequisites

- Windows 10 or later  
- Python 3.11+  
- CMake + a C++ toolchain (Visual Studio Build Tools) **only if** you want the optional native DLL  

## Install (Python only)

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m nodeflow
```

The editable install adds the `src/` package to your environment so `python -m nodeflow` resolves.

You should see the NodeFlow desktop window. Use **Start backend** to open the **TLS** listener on port **9843** (LAN). Enter the shown **host:port** on your mobile client — see [protocol.md](protocol.md).

### Windows firewall

If the phone cannot connect, allow **inbound TCP 9843** for Python/private networks.

## Optional: build native DLL

```powershell
cd native
mkdir build
cd build
cmake ..
cmake --build . --config Release
```

After a successful build, restart `python -m nodeflow`; the status line should report the native CRC self-check when the DLL is discoverable under `native/build/Release/nodeflow_native.dll`.

## Troubleshooting

- **PyQt missing**: `pip install PyQt6`  
- **`pyuic6` / Scripts not on PATH**: pip warns when `...\Python\...\Scripts` is missing from PATH. The GUI app still runs via `python -m nodeflow`. To fix scripts globally, add that `Scripts` folder to your user PATH, or always use `python -m pip ...` with the same interpreter you want.  
- **Port in use**: another process may be bound to `9843`; change `STREAM_TLS_PORT` in `src/nodeflow/backend_service.py`  
- **DLL not loaded**: confirm path and MSVC runtime installed; the app runs without the DLL using Python fallbacks only for diagnostics text  

Python **3.14** is fine for this repo as long as `pip install PyQt6` resolves wheels (your install log shows `cp314` wheels for PyQt6-sip, which confirms compatibility).

Playback uses **PyQt6 Multimedia** (`QAudioSink`), not NumPy — older CPUs without **x86-64-v2** are supported without special NumPy wheels.
