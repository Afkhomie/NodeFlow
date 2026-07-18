# NodeFlow LAN streaming protocol (v2)

PC listens on **`0.0.0.0:9843`** with **TLS**.

## Binary frame

Every message:

| Offset | Size | Field |
|--------|------|--------|
| 0 | 4 | Magic ASCII `NF01` |
| 4 | 1 | Protocol version `2` |
| 5 | 1 | Message type |
| 6 | 2 | Flags (big-endian) |
| 8 | 4 | Payload length `N` (big-endian uint32) |
| 12 | `N` | Payload |

### Message Types

| Type | Name | Direction | Payload |
|------|------|-----------|---------|
| `1` | `MSG_VIDEO_JPEG` | Client -> Server | Raw JPEG bytes |
| `2` | `MSG_AUDIO_F32` | Client -> Server | float32 LE samples |
| `3` | `MSG_PAIR_REQUEST`| Client -> Server | 6-char UTF-8 code |
| `4` | `MSG_QUALITY_SET` | Client -> Server | UTF-8 "Low", "Mid", "High" |
| `5` | `MSG_AUDIO_MUTE`  | Client -> Server | Empty (Flags: 1=Mute, 0=Unmute) |
| `6` | `MSG_VIDEO_TOGGLE`| Client -> Server | Empty (Flags: 1=On, 0=Off) |
| `128`| `MSG_SERVER_ACK`  | Server -> Client | Empty |
| `129`| `MSG_SERVER_ERROR`| Server -> Client | `uint16 code` + UTF-8 message |
| `130`| `MSG_SERVER_SHUTDOWN`| Server -> Client| UTF-8 message |
| `131`| `MSG_PAIR_ACCEPT` | Server -> Client | Empty |

### Error Codes (Type 129)

| Code | Name | Meaning |
|------|------|---------|
| `1` | `ERR_BAD_VERSION` | Version mismatch |
| `2` | `ERR_PAYLOAD_TOO_LARGE` | Payload > 2MB |
| `3` | `ERR_RATE_LIMITED` | Connection replaced |
| `4` | `ERR_INVALID_PAIRING` | Wrong code |

## Connection Flow

1. Client connects via TLS.
2. Client sends `MSG_PAIR_REQUEST` with the 6-digit code.
3. Server responds with `MSG_PAIR_ACCEPT` or `ERR_INVALID_PAIRING`.
4. Streaming begins.

## QR Code Deep Link

Format: `nodeflow://connect?host=<IP>&port=<PORT>&code=<CODE>`
Scanning this from a generic scanner should ideally open the NodeFlow app and pre-fill details.
