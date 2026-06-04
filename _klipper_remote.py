import sys, json, socket, struct, base64

payload_b64 = sys.argv[1]
payload = base64.b64decode(payload_b64)

sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
sock.connect('/tmp/klippy_uds')

length = struct.pack('<I', len(payload))
sock.sendall(length + payload)
sock.shutdown(socket.SHUT_WR)

response = b''
while True:
    chunk = sock.recv(4096)
    if not chunk:
        break
    response += chunk

sock.close()

if len(response) >= 4:
    resp_len = struct.unpack('<I', response[:4])[0]
    print(response[4:4+resp_len].decode('utf-8', errors='replace'))
