import re

with open('src/nodeflow/phase1_tcp.py', 'r') as f:
    content = f.read()

# Replace the docstring
content = content.replace(
    '"""Plain TCP server that accepts HELLO <CODE> and replies OK/REJECT."""',
    '"""Phase 1: Pure transport layer (no validation, always ACK)."""'
)

# Replace code parameter logging
content = content.replace(
    'code={self._pairing_code}',
    'code=phase1'
)

# Replace NET-ACCEPT with CLIENT_CONNECTED  
content = content.replace(
    'f"[NET-ACCEPT] peer={peer_addr}"',
    'f"[CLIENT_CONNECTED] peer={peer_addr}"'
)

# Replace the read line logic with raw recv
old_handler = '''try:
                        line = self._read_line(client)
                    except OSError as exc:
                        self._log(f"[PROTO-READ-FAIL] peer={peer_addr} reason={exc}")
                        continue

                    self._log(f"[PROTO-RECV] peer={peer_addr} msg={line!r}")'''

new_handler = '''try:
                        data = client.recv(4096)
                        if data:
                            self._log(f"[RECV] peer={peer_addr} bytes={len(data)}")
                            client.sendall(b"ACK\\n")
                            self._log(f"[ACK_SENT] peer={peer_addr}")
                        else:
                            self._log(f"[RECV-EMPTY] peer={peer_addr}")
                    except socket.timeout:
                        self._log(f"[RECV-TIMEOUT] peer={peer_addr}")
                    except OSError as exc:
                        self._log(f"[RECV-FAIL] peer={peer_addr} reason={exc}")'''

content = content.replace(old_handler, new_handler)

# Remove the _read_line method
content = re.sub(r'\n    @staticmethod\n    def _read_line.*?\.strip\(\)', '', content, flags=re.DOTALL)

with open('src/nodeflow/phase1_tcp.py', 'w') as f:
    f.write(content)

print('✅ Phase 1 TCP Server cleaned: pure transport, no validation')
