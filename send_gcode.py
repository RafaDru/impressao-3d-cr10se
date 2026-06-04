#!/usr/bin/env python3
import socket
import json
import sys

SOCKET_PATH = '/tmp/klippy_uds'

def send_gcode(command):
    """Envia comando GCode via socket Unix do Klipper"""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(SOCKET_PATH)
        
        # Formato Klipper Moonraker API
        msg = json.dumps({
            'id': 1,
            'method': 'gcode',
            'params': {'script': command}
        })
        
        s.send(msg.encode() + b'\n')
        response = s.recv(4096)
        s.close()
        
        return response.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Erro: {e}"

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'M105'
    print(f"Enviando: {cmd}")
    result = send_gcode(cmd)
    print(f"Resultado: {result}")