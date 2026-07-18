# NodeFlow

**AI Coding Agent:** Devin CLI

Desktop **system application** for Windows: **PyQt6** UI, **Python** services, optional **C++** DLL under `native/`.

There is **no browser-based control plane** in this rework; behaviour and structure are documented under **`docs/`** only.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m nodeflow
```

See **[docs/README.md](docs/README.md)** for the documentation index.

**Android client:** **[docs/android-build.md](docs/android-build.md)** — Gradle wrapper is under [`android`](android); use **`scripts\build_install_android.ps1`** (build + `adb install`) and **`scripts\run_pc_client.ps1`** for the PC app.

