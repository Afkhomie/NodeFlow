#!/usr/bin/env python3
"""TCP listener for Phase 1 HELLO/OK handshake validation."""

import socket
import sys

VALID_CODES = {"TESTOK"}  # 6-char code for handshake test

def validate_hello(msg: str) -> tuple[bool, str]:
    """Parse and validate HELLO <CODE> message.
    
    Returns: (is_valid, code_extracted)
    """
    parts = msg.strip().split()
    if len(parts) != 2:
        return False, ""
    if parts[0] != "HELLO":
        return False, ""
    code = parts[1]
    if len(code) != 6:
        return False, code
    if code not in VALID_CODES:
        return False, code
    return True, code

def main():
    port = 9843
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind(("0.0.0.0", port))
        server_socket.listen(1)
        print(f"[PHASE1-LISTEN] 0.0.0.0:{port}")
        sys.stdout.flush()
    except OSError as e:
        print(f"[PHASE1-BIND-FAIL] {e}")
        sys.exit(1)
    
    connection_count = 0
    try:
        while True:
            print(f"[PHASE1-WAIT] accept (conn #{connection_count + 1})")
            sys.stdout.flush()
            client, addr = server_socket.accept()
            connection_count += 1
            
            print(f"[PHASE1-ACCEPT] peer={addr[0]}:{addr[1]} conn#{connection_count}")
            sys.stdout.flush()
            
            try:
                client.settimeout(5.0)
                # Read HELLO line
                data = client.recv(1024)
                if not data:
                    print(f"[PHASE1-EOF] peer={addr[0]}:{addr[1]} (empty)")
                    client.close()
                    print(f"[PHASE1-CLOSE] conn#{connection_count}")
                    sys.stdout.flush()
                    continue
                
                msg = data.decode('utf-8', errors='ignore')
                print(f"[PHASE1-RECV-RAW] {len(data)} bytes: {msg!r}")
                sys.stdout.flush()
                
                # Validate handshake
                is_valid, code = validate_hello(msg)
                if is_valid:
                    print(f"[PHASE1-VALID] code={code}")
                    response = "OK\n"
                else:
                    print(f"[PHASE1-INVALID] code={code}")
                    response = "REJECT\n"
                
                # Send response
                client.send(response.encode('utf-8'))
                print(f"[PHASE1-SEND] {response.strip()!r}")
                sys.stdout.flush()
                
                client.close()
                print(f"[PHASE1-CLOSE] conn#{connection_count}")
                sys.stdout.flush()
                
            except socket.timeout:
                print(f"[PHASE1-TIMEOUT] peer={addr[0]}:{addr[1]}")
                client.close()
                print(f"[PHASE1-CLOSE] conn#{connection_count}")
                sys.stdout.flush()
            except Exception as e:
                print(f"[PHASE1-ERROR] {e}")
                client.close()
                print(f"[PHASE1-CLOSE] conn#{connection_count}")
                sys.stdout.flush()
    except KeyboardInterrupt:
        print("[PHASE1-STOP] interrupted")
    finally:
        server_socket.close()
        print("[PHASE1-STOP] listener closed")

if __name__ == "__main__":
    main()
