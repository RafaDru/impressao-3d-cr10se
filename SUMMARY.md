# CR-10 SE - Summary da Sessão

**Atualizado:** 2026-06-03 22:00  
**Versão:** V4

## Objetivo
Imprimir suporte de câmera para CR-10 SE: **BASE** → **CLIPS** → **PARAFUSO**

## Estado Atual
| Item | Status |
|------|--------|
| **BASE_OTIMIZADO.gcode** | ✅ **IMPRESSO** (~72min, 90% qualidade, última camada falhou) |
| **CLIPS_OTIMIZADO.gcode** | ✅ **IMPRESSO** (~9min, sem falhas, PTFE novo) |
| **PARAFUSO_OTIMIZADO.gcode** | ❌ **CANCELADO** (sd_pos=407, será reinvertido) |
| **PARAFUSO_INVERTIDO_OTIMIZADO.gcode** | ⏳ **AGUARDANDO** (invertido, sem suportes) |

## Mudanças Recentes
1. **PTFE trocado** (pedaço do vizinho) — resolveu entupimentos
2. **PARAFUSO cancelado** — será impresso INVERTIDO (rosca p/cima, base na mesa)
3. **Pipeline de qualidade criado** (`quality_pipeline.py`) — nenhum GCode imprime sem análise
4. **Watchdog híbrido** (`print_watchdog.py`) — OpenCV + LLM opcional para detecção de falhas
5. **STL re-fatiado** com PrusaSlicer 2.9.5 (`--rotate-x 180`)

## Arquitetura de Conexão
```
PC (CLI) ── SSH ──► Klipper (porta 22, root)
         ── WS  ──► cx_ai_middleware (porta 9999)
         ── HTTP ─► Upload de arquivos (porta 80)
         ── HTTP ─► MJPG Streamer (porta 8080 → watchdog)
         
Klipper ↔ cx_ai_middleware via Unix Socket /tmp/klippy_uds
```

## Pipeline de Qualidade (V4)
```
GCode ──► quality_pipeline.py
             1. ANALISE (temperatura, BED_MESH, PA)
             2. OTIMIZA (injeta calibrações, ajusta parâmetros)
             3. MONITORA (watchdog OpenCV + LLM opcional)
             4. POS-ANALISE (avalia qualidade, registra ajustes)
         ──► Impressão monitorada pela câmera
```

## Descobertas-Chave
1. **WebSocket (9999)** é ponte para o `cx_ai_middleware` — comandos `get`/`set` controlam a UI
2. **Klipper API nativa** via `/tmp/klippy_uds` é o caminho correto (usado pela UI)
3. **Iniciar pela tela** é o método mais confiável — usa `SDCARD_PRINT_FILE` via Klipper API
4. ~~PTFE tube danificado~~ ✅ **PTFE trocado** — calor de 240°C degradou o original
5. **default_extruder_temp** corrigido de 240→215 no `gcode_macro.cfg`
6. **Print_smart.py** (PTY) tem buffer limitado — alternativa menos confiável
7. **BED_MESH_CALIBRATE** injetado no início de cada GCode (automatizado)
8. **PrusaSlicer CLI** funcional com `--load config.ini` e transformações 3D
9. **PARAFUSO invertido** elimina necessidade de suportes (base na mesa, rosca p/cima)

## Prints Realizados (Sessão Completa)
| Peça | Arquivo | Temp | Tempo | Resultado |
|------|---------|------|-------|-----------|
| Cubo teste | `flow_test.gcode` | 220°C | ~10min | ✅ Ok |
| Case externo | `Case_Externo_OTIMIZADO.gcode` | 215°C | ~30min | ❌ Entupiu (PTFE antigo) |
| BASE | `BASE_OTIMIZADO.gcode` | 215°C | ~72min | ✅ 90% (última camada falhou) |
| CLIPS | `CLIPS_OTIMIZADO.gcode` | 215°C | ~9min | ✅ Perfeito (PTFE novo) |
| PARAFUSO | ~~original~~ | 215°C | - | ❌ Cancelado (será invertido) |

## Scripts do Pipeline
| Script | Função |
|--------|--------|
| `pipeline.py` | **Pipeline unificado** — STL → fatia → otimiza → analisa → sobe → inicia → monitora |
| `gcode_optimizer.py` | Otimiza GCode (BED_MESH, PA, temperatura, qualidade) |
| `print_watchdog.py` | Monitor híbrido OpenCV + LLM (detecta falhas, para impressão) |
| `klipper_socket.py` | **Klipper Native API** via socket Unix (substitui WebSocket) |
| `klipper_ssh.py` | Conexão SSH direta com Klipper |
| `creality_ws.py` | Interface WebSocket (status/start/stop/pause) |
| `upload_big.py` | Upload via pipe SSH único (base64) |
| `snapshot_monitor.py` | Snapshots periódicos da câmera (30s) |
| `_klipper_remote.py` | Script auxiliar (vai pra impressora) |

## Configuração do PrusaSlicer (PARAFUSO INVERTIDO)
- **Config:** `PARAFUSO_INVERTIDO_OTIMIZADO.gcode` (369KB, 13.477 linhas)
- **Transformação:** `--rotate-x 180` (inverteu o STL)
- **Orientation:** Base na mesa, rosca do parafuso para cima
- **Brim:** 8mm
- **Suportes:** ❌ Desnecessário na orientação invertida
- **Temp:** 215°C bico / 60°C mesa

## Problemas Conhecidos
- ~~PTFE tube degradado~~ ✅ **RESOLVIDO** — tubo trocado por peça do vizinho
- Filamento quebradiço por umidade (secar 50°C/4-6h)
- API WebSocket `opGcodeFile` inconsistente
- Temperatura alvo da UI sobrescreve GCode
- PrusaSlicer CLI requer `--load config.ini` (não aceita profiles diretamente)

## Próximos Passos
1. ✅ Iniciar **PARAFUSO_INVERTIDO_OTIMIZADO.gcode** (watchdog ativo)
2. Validar encaixe das 3 peças (BASE + CLIPS + PARAFUSO invertido)
3. Se qualidade boa → ajustar pipeline para próximas impressões
4. Se entupimentos voltarem → verificar PTFE novo
