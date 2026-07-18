# Architecture

## Layers

1. **Presentation (PyQt6)**  
   Single desktop process: main window, logging, controls to start/stop local services. No embedded HTML stack and no dependency on a web UI for core operation.

2. **Python runtime**  
   Business logic, networking (TCP/asyncio for future device protocols), integration with OS APIs. Keeps iteration speed high.

3. **C++ (`native/`)**  
   Optional performance-sensitive helpers (checksums, buffers, codecs later). Exposed to Python via `ctypes` through `nodeflow.native_bridge`.

## LAN streaming service

The desktop app opens **`0.0.0.0:9843`** with **TLS** so phones on the same Wi‑Fi can connect securely (self-signed cert under `src/nodeflow/certs/`). Payloads use a small binary framing (`NF01` …) for **JPEG video** and **44.1 kHz float32 audio**. See [protocol.md](protocol.md).

## Repository layout

```
src/nodeflow/     Python package (GUI + services)
native/           CMake project producing nodeflow_native.dll (Windows)
docs/             All markdown/text documentation (this tree)
```

## Future work (not in the scaffold)

- Native Android/iOS clients talking binary/WebSocket to the PC listener or a dedicated daemon  
- Hardware capture pipelines bound into C++ where profiling demands it  
- Installer code signing and auto-update channels  

Document those decisions here when implemented.
