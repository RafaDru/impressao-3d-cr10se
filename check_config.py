#!/usr/bin/env python3
import paramiko

HOST = '192.168.18.200'
PORT = 22
USERNAME = 'root'
PASSWORD = 'Creality2023'

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, port=PORT, username=USERNAME, password=PASSWORD, timeout=10)

print("=== VERIFICANDO CONFIGURACAO ATIVA ===\n")

# Ver configuração atual do Klipper
cmds = [
    ("cat /usr/data/printer_data/config/printer.cfg", "Configuracao Klipper"),
    ("ls -la /usr/data/printer_data/config/", "Arquivos de config"),
    ("wc -l /usr/data/printer_data/config/printer.cfg", "Tamanho config"),
]

for cmd, desc in cmds:
    print(f"\n--- {desc} ---")
    stdin, stdout, stderr = client.exec_command(cmd)
    output = stdout.read().decode('utf-8', errors='ignore')
    # Limita output para evitar problemas
    lines = output.split('\n')[:50]
    for line in lines[:30]:
        try:
            print(line)
        except:
            pass

# Ver socket do Klipper
print("\n=== SOCKET KLIPPER ===")
stdin, stdout, stderr = client.exec_command("ls -la /tmp/klippy* 2>/dev/null")
print(stdout.read().decode())

# Ver parâmetros do extrusor
print("\n=== PARAMETROS DO EXTRUSOR ===")
stdin, stdout, stderr = client.exec_command("grep -A 20 '\\[extruder\\]' /usr/data/printer_data/config/printer.cfg | head -30")
print(stdout.read().decode('utf-8', errors='ignore'))

# Ver parâmetros de movimento
print("\n=== PARAMETROS DE MOVIMENTO ===")
stdin, stdout, stderr = client.exec_command("grep -A 10 '\\[printer\\]' /usr/data/printer_data/config/printer.cfg | head -15")
print(stdout.read().decode('utf-8', errors='ignore'))

client.close()