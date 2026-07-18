/**
 * Optional native helpers for NodeFlow (Windows DLL or .so).
 * Build: native/build via CMake (see docs/quickstart.md).
 */
#include <cstddef>
#include <cstdint>

#if defined(_WIN32) && defined(NODEFLOW_EXPORTS)
#define NODEFLOW_API __declspec(dllexport)
#else
#define NODEFLOW_API
#endif

extern "C" {

// IEEE CRC-32 (same polynomial as Python zlib.crc32)
NODEFLOW_API uint32_t nodeflow_crc32(const uint8_t* data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint32_t>(data[i]);
        for (int k = 0; k < 8; ++k) {
            uint32_t mask = static_cast<uint32_t>(-(static_cast<int>(crc & 1u)));
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

}  // extern "C"
