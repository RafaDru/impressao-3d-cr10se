# Arquitetura de Comunicação — CR-10 SE

## Visão Geral

A CR-10 SE roda **Klipper** (fork Creality) com um middleware customizado chamado `cx_ai_middleware` que faz a ponte entre a touchscreen UI e o Klipper.

```
┌─────────────┐     HTTP/WS      ┌──────────────────┐
│  Touchscreen │◄────────────────►│                  │
│   (DWIN UI)  │  porta 9999 WS   │  cx_ai_middleware│
└─────────────┘                   │                  │
                                  │  (processo root) │
┌─────────────┐     JSON-RPC      │         │        │
│  Klipper    │◄────────────────►│   Unix Socket     │
│  (klippy)   │  /tmp/klippy_uds  │  /tmp/klippy_uds │
└──────┬──────┘                   └──────────────────┘
       │
       │ USB/Serial
       ▼
┌─────────────┐
│   MCU       │
│ (STM32)     │
└─────────────┘
```

## Portas de Rede

| Porta | Serviço | Finalidade |
|-------|---------|------------|
| 22 | SSH | Acesso root à impressora |
| 80 | HTTP | Interface web + upload de arquivos |
| 443 | HTTPS | (Não implementado) |
| 8080 | MJPG Streamer | Streaming de vídeo da câmera |
| 9999 | WebSocket | API do cx_ai_middleware |

## APIs Disponíveis

### 1. API Klipper Nativa (Unix Socket)
- **Socket:** `/tmp/klippy_uds`
- **Protocolo:** JSON-RPC com prefixo de 4 bytes (little-endian) indicando tamanho
- **Klipper iniciado com:** `-a /tmp/klippy_uds`
- **Comandos úteis:**
  - `{"jsonrpc":"2.0","method":"gcode/script","params":{"script":"GCODE"},"id":1}`
  - `{"jsonrpc":"2.0","method":"object/query","params":{"objects":{"print_stats":null}},"id":1}`
- **Iniciar print:** `SDCARD_PRINT_FILE FILENAME=/usr/data/printer_data/gcodes/arquivo.gcode`
- **Comandos SD:** M20 (list), M23 (select), M24 (start), M25 (pause), M27 (status)

### 2. WebSocket (porta 9999) — cx_ai_middleware
- **GET:** `{"method":"get","params":{"op":"reqProbedMatrix"}}` — retorna status completo
- **SET (start print):** `{"method":"set","params":{"opGcodeFile":"printprt:/usr/data/printer_data/gcodes/arquivo.gcode"}}`
- **Limitação:** `opGcodeFile` funciona de forma inconsistente (validações do middleware)

### 3. HTTP Upload
- **Endpoint:** `POST http://192.168.18.200/upload/<filename>`
- **Formato:** `multipart/form-data`
- **Exemplo:** `curl -F "file=@arquivo.gcode" http://192.168.18.200/upload/arquivo.gcode`

### 4. SSH
- **User:** root / **Senha:** Creality2023
- Acesso total ao sistema de arquivos e processos
- Ideal para upload, modificação de config, debug

## Estrutura de Diretórios na Impressora

```
/usr/data/printer_data/
├── config/
│   ├── printer.cfg          # Config principal Klipper
│   ├── printer_params.cfg   # Parâmetros do fabricante
│   ├── gcode_macro.cfg      # Macros GCode (temperaturas)
│   ├── factory_printer.cfg  # Config de fábrica
│   └── sensorless.cfg       # Config sensorless
├── gcodes/                  # GCodes para impressão
├── logs/
│   └── klippy.log           # Log principal
└── database/                # Banco de dados da UI
```

## Processos Relevantes

| PID | Processo | Descrição |
|-----|----------|-----------|
| 1285 | `klippy.py` | Klipper host (com `-a /tmp/klippy_uds`) |
| 1294 | `cx_ai_middleware` | Middleware Creality (bridge UI↔Klipper) |
| - | `mjpg_streamer` | Streaming de câmera (porta 8080) |

## Referências
- [Klipper API Server](https://www.klipper3d.org/API_Server.html)
- [CR-10SE_Klipper (GitHub)](https://github.com/CrealityOfficial/CR-10SE_Klipper)
- [Creality Wiki — Root Permissions](https://wiki.creality.com/en/cr-series/cr-10-se/quick-start-guide/firmware-open-source/tutorial-on-opening-root-permissions)
