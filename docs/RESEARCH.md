# Research Log — CR-10 SE

## Descobertas Técnicas

### Klipper API via Unix Socket
- Klipper é iniciado com `-a /tmp/klippy_uds` (API server ativado)
- Protocolo: JSON-RPC com **prefixo de 4 bytes** (unsigned int, little-endian) indicando tamanho da mensagem
- A UI da impressora usa esta API através do `cx_ai_middleware`
- Comando para iniciar print: `SDCARD_PRINT_FILE FILENAME=<path>`
- Alternativa: `M23 <filename>` + `M24`
- **Referência:** [Klipper API Server Documentation](https://www.klipper3d.org/API_Server.html)

### virtual_sdcard Module (Klipper)
- Lê GCode em **chunks de 8KB**
- Processa via `gcode.run_script()` no reactor loop do Klipper
- Usa **mutex** para sincronização com outros comandos
- Delay de 50ms entre comandos (não bloqueante)
- Suporte nativo para pause/resume/cancel
- **Referência:** `klippy/extras/virtual_sdcard.py` no [Klipper GitHub](https://github.com/Klipper3d/klipper)

### cx_ai_middleware
- Processo separado que faz ponte entre touchscreen UI e Klipper
- Fala JSON-RPC com Klipper via `/tmp/klippy_uds`
- Expõe API WebSocket na porta 9999 para a UI
- Valida arquivos antes de iniciar print (pode rejeitar com base em nome/formato)
- Pode sobrescrever temperaturas definidas pelo GCode

### Por que a Tela Funciona Melhor
1. UI → `cx_ai_middleware` → Klipper API (`SDCARD_PRINT_FILE`)
2. Klipper ativa `virtual_sdcard` que gerencia tudo (buffer, timing, pause)
3. Nossa abordagem PTY (`/tmp/printer`) escreve em buffer serial sem flow control

## Creality Cloud

### Visão Geral
Creality Cloud é a plataforma oficial da Creality para gerenciamento remoto de impressoras. Permite:
- Upload remoto de arquivos GCode
- Iniciar prints remotamente
- Monitoramento de status e temperatura
- Transmissão de vídeo
- Time-lapse automático

### Como Funciona na CR-10 SE
A CR-10 SE tem WiFi integrado e conecta-se diretamente ao Creality Cloud (sem necessidade de WiFi Box).

### Requisitos
1. App Creality Cloud (Android/iOS)
2. Conta Creality Cloud
3. Adicionar impressora ao app (via WiFi)
4. Token de autenticação (Bearer) em Settings > Developer Options

### API
- **Endpoint:** Porta 80 (HTTP) ou 443 (HTTPS)
- **Autenticação:** Bearer token
- **Compatível com:** Ender series, CR series, Creality printers com WiFi
- **MCP Server:** Existe integração via [mcp-3D-printer-server](https://github.com/DMontgomery40/mcp-3D-printer-server) (suporta Creality Cloud)

### Uso Estratégico
Para nosso caso (PC e impressora na mesma rede), os métodos diretos (SSH, HTTP upload, tela) são mais rápidos e confiáveis. Creality Cloud é útil para:
- Iniciar prints quando fora de casa
- Monitorar remotamente
- Usar o fatiador em nuvem do Creality Cloud

## PrusaSlicer CLI

### Instalação
```powershell
winget install Prusa3D.PrusaSlicer
```

### Uso
```powershell
& "C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer-console.exe" `
  --load "C:\Users\rafae\Documents\Impressão 3D\config.ini" `
  --output "output.gcode" `
  "model.stl"
```

### Parâmetros Críticos no CLI
```
--first-layer-bed-temperature=60
--first-layer-extrusion-temperature=215
--temperature=215
--bed-temperature=60
--filament-diameter=1.75
--nozzle-diameter=0.4
--layer-height=0.2
--fill-density=15%
```

## OrcaSlicer CLI
- Testado: **sem modo CLI headless funcional** na versão disponível
- Alternativa: PrusaSlicer CLI mantido como oficial

## Referências Externas
- [Klipper API Server](https://www.klipper3d.org/API_Server.html)
- [Klipper G-Codes](https://www.klipper3d.org/G-Codes.html)
- [Creality Cloud](https://www.crealitycloud.com/)
- [Creality Wiki — CR-10 SE](https://wiki.creality.com/en/cr-series/cr-10-se)
- [CR-10SE_Klipper (GitHub)](https://github.com/CrealityOfficial/CR-10SE_Klipper)
- [mcp-3D-printer-server (GitHub)](https://github.com/DMontgomery40/mcp-3D-printer-server)
