#!/usr/bin/env python3
"""
Cliente SSH para enviar comandos GCode diretamente ao Klipper
 usando o socket Unix do Klipper (/tmp/klippy_uds)
"""

import paramiko
import socket
import json
import time
import sys
import io

# Forçar encoding UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

HOST = '192.168.18.200'
PORT = 22
USERNAME = 'root'
PASSWORD = 'Creality2023'

def send_via_socket(ssh_client, gcode):
    """Envia comando GCode via socket Unix do Klipper"""
    # Envia via shell usando socat ou redirecionamento
    cmd = f"echo '{gcode}' | socat - UNIX-CONNECT:/tmp/klippy_uds"
    stdin, stdout, stderr = ssh_client.exec_command(cmd, timeout=10, get_pty=True)
    return stdout.read().decode('utf-8', errors='ignore')

def get_status(ssh_client):
    """Obtém status completo via SSH"""
    stdin, stdout, stderr = ssh_client.exec_command("cat /tmp/klippy_state.json 2>/dev/null | head -50", get_pty=True)
    return stdout.read().decode('utf-8', errors='ignore')

def main():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, port=PORT, username=USERNAME, password=PASSWORD, timeout=10)
    
    print("[OK] Conectado ao Klipper via SSH\n")
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == "status":
            print("=== STATUS ATUAL ===")
            status = get_status(client)
            print(status if status else "Sem status")
            
        elif cmd == "shell":
            if len(sys.argv) > 2:
                command = " ".join(sys.argv[2:])
                print(f"Executando: {command}")
                stdin, stdout, stderr = client.exec_command(command, get_pty=True)
                print(stdout.read().decode('utf-8', errors='ignore'))
            else:
                print("Uso: python klipper_ssh.py shell <comando>")

        elif cmd == "gcode":
            if len(sys.argv) > 2:
                gcode = " ".join(sys.argv[2:])
                print(f"Enviando: {gcode}")
                result = send_via_socket(client, gcode)
                print(f"Resultado: {result}")
            else:
                print("Uso: python klipper_ssh.py gcode <comando>")
        
        elif cmd == "logs":
            print("=== LOGS KLIPPER ===")
            stdin, stdout, stderr = client.exec_command("tail -100 /usr/data/printer_data/logs/klippy.log", get_pty=True)
            print(stdout.read().decode('utf-8', errors='ignore'))
            
        elif cmd == "sendfile":
            if len(sys.argv) > 2:
                remote_file = " ".join(sys.argv[2:-1]) if len(sys.argv) > 3 else sys.argv[2]
                delay = sys.argv[-1] if len(sys.argv) > 3 else "0.5"
                # Usa cat para ler o arquivo e loop simples no shell
                cmd = f"cat '{remote_file}' | grep -v '^;' | grep -v '^$' | while read line; do echo \"$line\" > /tmp/printer; sleep {delay}; done"
                print(f"Executando comando: {cmd}")
                stdin, stdout, stderr = client.exec_command(cmd, get_pty=True, timeout=3600)
                print("Enviando GCode...")
                for line in iter(stdout.readline, ""):
                    print(line, end="")
                print("Concluído!")
            else:
                print("Uso: python klipper_ssh.py sendfile <caminho_remoto> [delay]")
                
    client.close()

if __name__ == "__main__":
    main()
