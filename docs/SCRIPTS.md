# Scripts Reference — CR-10 SE

## Scripts Base (PC)

### `klipper_ssh.py`
Cliente SSH para comunicação direta com Klipper.
```bash
python klipper_ssh.py shell "comando"
python klipper_ssh.py shell "tail -10 /usr/data/printer_data/logs/klippy.log"
```
- Usa `plink.exe` (PuTTY) ou SSH nativo
- Conexão: root@192.168.18.200

### `creality_ws.py`
Interface WebSocket para API da impressora (porta 9999).
```bash
python creality_ws.py status          # Status atual
python creality_ws.py print "arquivo" # Iniciar print (opGcodeFile)
python creality_ws.py pause           # Pausar
python creality_ws.py stop            # Cancelar
```

### `snapshot_monitor.py`
Captura snapshots periódicos da câmera MJPG-streamer.
```bash
python snapshot_monitor.py [intervalo_segundos] [pasta_destino]
```
- Default: 30s para `monitor/`
- Usa: `http://192.168.18.200:8080/?action=snapshot`

### `upload_big.py`
Upload de arquivos via pipe SSH único (lida com arquivos grandes).
```bash
python upload_big.py <arquivo_local> <caminho_remoto>
```
- Exemplo: `python upload_big.py CLIPS_OTIMIZADO.gcode /usr/data/printer_data/gcodes/CLIPS_OTIMIZADO.gcode`

### `print_monitor.py`
Monitor com snapshot + análise de status.
```bash
python print_monitor.py
```

## Scripts Remotos (na Impressora)

### `print_smart.py` (`/tmp/print_smart.py`)
Envia GCode linha a linha para `/tmp/printer` (PTY) com delay adaptativo.
```bash
python3 /tmp/print_smart.py <arquivo.gcode> [delay_inicial]
```
- Delay inicial: 0.15s (padrão)
- Aumenta delay automaticamente em caso de `BlockingIOError`
- **Limitação:** Buffer PTY limitado (~4-64KB), sem flow control do Klipper
- **Status:** Fallback — usar apenas quando UI não disponível

### `start_klipper_print.py` (`/tmp/start_klipper_print.py`)
Inicia print via API nativa do Klipper (Unix socket).
```bash
python3 /tmp/start_klipper_print.py <caminho_completo>
```
- Usa: `SDCARD_PRINT_FILE FILENAME=<path>` via JSON-RPC
- Socket: `/tmp/klippy_uds`
- **Status:** Experimental — formato exato do protocolo sendo validado

## Pipeline de Qualidade (V4)

### `pipeline.py` — Pipeline Unificado (RECOMENDADO)
Pipeline completo que faz tudo em um comando: STL → GCode → Peça final.
```bash
# STL → fatiar + otimizar + analisar + instruir inicio pela tela
python pipeline.py peça.stl --rotate-x 180

# GCode → otimizar + analisar + instruir inicio pela tela
python pipeline.py peça.gcode --tier high

# Modos de inicio:
#   --mode screen  (recomendado) Instrui usuario a iniciar pela tela
#   --mode api     Tenta via Klipper native API (SDCARD_PRINT_FILE)
#   --mode ws      Fallback via WebSocket (inconsistente)
```
- Integra todas as etapas: fatiamento → otimização → análise → upload → monitor
- Documenta a evolução: tela da CR-10 SE é o método mais confiável para iniciar
- Watchdog iniciado automaticamente em background
- Cria relatório de análise em `/analises/`

### `quality_pipeline.py` — Pipeline de Qualidade (legado)
Pipeline oficial que orquestra todo o fluxo de impressão.
```bash
python quality_pipeline.py <arquivo.gcode> --tier high
python quality_pipeline.py <arquivo.gcode> --tier super --print  # +imprime
```
- Etapa 1: **ANALISE** — verifica temperatura, BED_MESH, PA, camadas
- Etapa 2: **OTIMIZA** — injeta calibrações e ajustes
- Etapa 3: **MONITORA** — inicia watchdog em background
- Etapa 4: **POS-ANALISE** — registra métricas para ajustes futuros
- **Regra:** Nenhum arquivo imprime sem passar pelo pipeline

### `gcode_optimizer.py`
Otimiza GCode com injeção de BED_MESH, PA e ajustes de qualidade.
```bash
python gcode_optimizer.py <arquivo.gcode> [draft|high|super]
```
- Injeta `BED_MESH_CALIBRATE` + `SET_PRESSURE_ADVANCE ADVANCE=0`
- Corrige `default_extruder_temp` para 215°C
- Gera `<arquivo>_OTIMIZADO.gcode`

### `print_watchdog.py`
Monitor híbrido que analisa frames da câmera em tempo real.
```bash
python print_watchdog.py
```
- **OpenCV:** detecção de stall (optical flow), spaghetti (bright ratio), mudança de área
- **LLM (opcional):** análise avançada via GPT-4o quando OpenCV acusa anomalia
- **Ação:** para impressão automaticamente em falha crítica
- **Intervalo:** 15s entre frames

## Modificações na Impressora

### `gcode_macro.cfg`
- **Alteração:** `variable_default_extruder_temp: 240` → `215`
- **Comando:** `sed -i 's/variable_default_extruder_temp: 240/variable_default_extruder_temp: 215/' /usr/data/printer_data/config/gcode_macro.cfg`
- **Efeito:** Temperatura padrão do bico reduzida para PLA

### GCodes com BED_MESH_CALIBRATE
Todo GCode enviado inclui no início:
```gcode
M204 S5000
G28
BED_MESH_CALIBRATE
G90
M104 S215
M140 S60
```
