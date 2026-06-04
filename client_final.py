#!/usr/bin/env python3
"""
Cliente final para operar a CR-10 SE via WebSocket
Permite enviar comandos GCode e controlar a impressora
"""

import asyncio
import websockets
import json
import sys
from datetime import datetime

PRINTER_IP = "192.168.18.200"
PRINTER_PORT = 9999

class CrealityClient:
    def __init__(self):
        self.ws = None

    async def connect(self):
        uri = f"ws://{PRINTER_IP}:{PRINTER_PORT}/"
        try:
            self.ws = await websockets.connect(uri, ping_interval=None)
            print(f"[OK] Conectado a {uri}")
            return True
        except Exception as e:
            print(f"[X] Erro: {e}")
            return False

    async def disconnect(self):
        if self.ws:
            await self.ws.close()
            print("[OK] Desconectado")

    async def send_gcode(self, gcode):
        """Envia comando GCode diretamente"""
        msg = json.dumps({
            "jsonrpc": "2.0",
            "method": "gcode/script",
            "params": {"script": gcode},
            "id": 1
        })

        await self.ws.send(msg)
        try:
            resp = await asyncio.wait_for(self.ws.recv(), timeout=3)
            return json.loads(resp)
        except:
            return None

    async def get_status(self):
        """Obtém status completo"""
        msg = json.dumps({"id": 1, "method": "info"})
        await self.ws.send(msg)
        try:
            resp = await asyncio.wait_for(self.ws.recv(), timeout=3)
            return json.loads(resp)
        except:
            return None

    async def home(self):
        """Home todos os eixos"""
        print("Executando G28 (Home)...")
        return await self.send_gcode("G28")

    async def bed_level(self):
        """Executa Bed Leveling (G29)"""
        print("Executando G29 (Bed Leveling)...")
        return await self.send_gcode("G29")

    async def get_temps(self):
        """Obtém temperaturas"""
        print("Consultando temperaturas (M105)...")
        return await self.send_gcode("M105")

    async def get_settings(self):
        """Obtém configurações (M503)"""
        print("Consultando configuracoes (M503)...")
        return await self.send_gcode("M503")

    async def get_endstops(self):
        """Obtém status dos endstops (M119)"""
        print("Consultando endstops (M119)...")
        return await self.send_gcode("M119")

    async def set_velocity(self, vel):
        """Define velocidade máxima"""
        print(f"Definindo velocidade: {vel} mm/s")
        return await self.send_gcode(f"M203 V{vel}")

    async def set_accel(self, accel):
        """Define aceleração máxima"""
        print(f"Definindo aceleracao: {accel} mm/s2")
        return await self.send_gcode(f"M201 A{accel}")

    async def move(self, axis, distance):
        """Move eixo específico"""
        print(f"Movendo {axis} {distance}mm...")
        return await self.send_gcode(f"G0 {axis}{distance}")

    async def fan_on(self, speed=255):
        """Liga ventoinha"""
        print(f"Ligando ventoinha (M106 S{speed})...")
        return await self.send_gcode(f"M106 S{speed}")

    async def fan_off(self):
        """Desliga ventoinha"""
        print("Desligando ventoinha (M107)...")
        return await self.send_gcode("M107")

    async def set_temp(self, temp, type="hotend"):
        """Define temperatura"""
        if type == "hotend":
            print(f"Definindo temperatura do nozzle: {temp}C (M104 S{temp})...")
            return await self.send_gcode(f"M104 S{temp}")
        elif type == "bed":
            print(f"Definindo temperatura da cama: {temp}C (M140 S{temp})...")
            return await self.send_gcode(f"M140 S{temp}")


async def main():
    client = CrealityClient()

    if not await client.connect():
        return

    if len(sys.argv) > 1:
        cmd = sys.argv[1]

        if cmd == "status":
            status = await client.get_status()
            if status:
                print(json.dumps(status, indent=2))

        elif cmd == "home":
            await client.home()

        elif cmd == "level" or cmd == "bedlevel":
            await client.bed_level()

        elif cmd == "temps":
            await client.get_temps()

        elif cmd == "settings":
            await client.get_settings()

        elif cmd == "endstops":
            await client.get_endstops()

        elif cmd == "fan":
            if len(sys.argv) > 2:
                speed = int(sys.argv[2])
                await client.fan_on(speed)
            else:
                await client.fan_on()

        elif cmd == "fan-off":
            await client.fan_off()

        elif cmd == "temp":
            if len(sys.argv) > 3:
                temp = int(sys.argv[2])
                tipo = sys.argv[3]
                await client.set_temp(temp, tipo)
            else:
                print("Uso: python client_final.py temp <temp> <hotend|bed>")

        elif cmd == "move":
            if len(sys.argv) > 4:
                axis = sys.argv[2].upper()
                dist = int(sys.argv[3])
                await client.move(axis, dist)
            else:
                print("Uso: python client_final.py move <X|Y|Z> <distancia>")

        elif cmd == "velocity":
            if len(sys.argv) > 2:
                vel = int(sys.argv[2])
                await client.set_velocity(vel)
            else:
                print("Uso: python client_final.py velocity <mm/s>")

        elif cmd == "accel":
            if len(sys.argv) > 2:
                accel = int(sys.argv[2])
                await client.set_accel(accel)
            else:
                print("Uso: python client_final.py accel <mm/s2>")

        elif cmd == "gcode":
            if len(sys.argv) > 2:
                gcode = " ".join(sys.argv[2:])
                print(f"Enviando: {gcode}")
                result = await client.send_gcode(gcode)
                if result:
                    print(json.dumps(result, indent=2))
            else:
                print("Uso: python client_final.py gcode <comando GCode>")

        elif cmd == "calibrate":
            print("=== INICIANDO CALIBRACAO COMPLETA ===")
            print("\n1. Home...")
            await client.home()
            await asyncio.sleep(2)

            print("\n2. Bed Leveling...")
            await client.bed_level()
            await asyncio.sleep(5)

            print("\n3. Verificando temperaturas...")
            await client.get_temps()

            print("\n4. Configurando parametros otimizados...")
            await client.set_velocity(200)
            await client.set_accel(1500)

            print("\n=== CALIBRACAO CONCLUIDA ===")

        else:
            print("Comando desconhecido")
    else:
        print("""
CLIENTE CR-10 SE - COMANDOS DISPONIVEIS:
========================================

python client_final.py status          - Ver status completo
python client_final.py home            - Home todos os eixos
python client_final.py level           - Executar bed leveling
python client_final.py temps           - Ver temperaturas
python client_final.py settings        - Ver configuracoes
python client_final.py endstops        - Ver fim de curso
python client_final.py fan [0-255]     - Ligar ventoinha
python client_final.py fan-off         - Desligar ventoinha
python client_final.py temp <t> hotend - Definir temp nozzle
python client_final.py temp <t> bed    - Definir temp cama
python client_final.py move X|Y|Z <d> - Mover eixo
python client_final.py velocity <v>   - Definir velocidade
python client_final.py accel <a>       - Definir aceleracao
python client_final.py gcode <cmd>    - Enviar comando GCode
python client_final.py calibrate       - Executar calibracao completa

Exemplos:
  python client_final.py gcode M503
  python client_final.py gcode G28
  python client_final.py move X 10
  python client_final.py velocity 150
  python client_final.py accel 1000
""")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())