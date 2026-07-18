# NodeFlow documentation

All project documentation lives under this folder.

| Document | Purpose |
|----------|---------|
| [architecture.md](architecture.md) | System-app design: Python + PyQt + C++, no browser UI |
| [quickstart.md](quickstart.md) | Install, run, firewall, optional native build |
| [protocol.md](protocol.md) | TLS LAN binary protocol for mobile → PC video/audio |
| [android-build.md](android-build.md) | Build/install APK; PC + phone checklist (`scripts/*.ps1`) |

## Direction

NodeFlow is being rebuilt as a **desktop system application** on Windows: native PyQt UI, Python orchestration, and small C++ helpers compiled to a DLL where useful. The previous browser-hosted control surface is intentionally removed from this codebase path.
