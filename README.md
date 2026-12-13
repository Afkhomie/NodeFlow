# NodeFlow

Windows desktop **system application** — **PyQt6** UI, **Python** services, optional **C++** DLL under `native/` — with an **Android companion client**.

> Pre-alpha, built with AI coding agents (Devin CLI). Behaviour and structure are documented under **`docs/`** — that is the source of truth. There is no browser-based control plane.

## Run (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m nodeflow
```

**Android client:** see [docs/android-build.md](docs/android-build.md) — Gradle wrapper is under [`android`](android); use **`scripts\build_install_android.ps1`** (build + `adb install`) and **`scripts\run_pc_client.ps1`** for the PC app.

Full documentation index: [docs/README.md](docs/README.md)
