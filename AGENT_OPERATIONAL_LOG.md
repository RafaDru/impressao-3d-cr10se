# AGENT_OPERATIONAL_LOG - Impressora CR-10 SE (F003)

## Status Inicial
- **Data**: 2026-05-26
- **Estado**: Agente de Gestão Autônoma Ativado.
- **Configuração**: Impressora com Acesso Root habilitado (SSH).
- **Missão**: Gerenciamento autônomo, troubleshooting, e otimização de impressões.

## Contexto Operacional
- **Equipamento**: Creality CR-10 SE.
- **Função atual**: Suporte de câmera (BASE + CLIPS + PARAFUSO invertido).
- **Monitoramento**: Câmera acoplada + Watchdog OpenCV + LLM opcional.
- **Conectividade**: Acesso via SSH (Root) configurado (IP: 192.168.18.200).
- **Pipeline de qualidade**: Ativado (quality_pipeline.py).
- **Regra de ouro V2**: Nenhum arquivo imprime sem passar pelo pipeline.

## Logs de Decisão e Atividades
- *Data 2026-05-26*: Agente inicializado. Conexão SSH confirmada via `klipper_ssh.py`.
- *Data 2026-05-27*: Impressão cancelada. Timelapse não gerado. Estrutura `IA Tools/` criada.
- *Data 2026-05-29*: 
  - Descoberta: `socat` não instalado na CR-10 SE. Solução: escrita direta em `/tmp/printer`.
  - **printer_agent.py** e **agent_cli.py** construídos e validados (status, temps, gcode, config, analyze, print).
  - **gcode_optimizer.py** criado: analisa, corrige temperaturas/velocidades/retração e injeta Bed Mesh + pré-aquecimento.
  - **watchdog_service.py** criado: monitora pasta de GCode da impressora, baixa automaticamente, otimiza e inicia impressão com Bed Mesh.
  - Arquitetura de serviços modulares estabelecida.
  - **Regra de ouro**: Antes de toda impressão → G28 + BED_MESH_CALIBRATE.
  - Impressão de teste do cubo estável (220°C, 65°C mesa, sem stalls).


- *Data 2026-06-03 (V4 - Final)*:
  - **PTFE trocado** — peça do vizinho, resolveu entupimentos recorrentes
  - **CLIPS** impresso com sucesso (~9min, stalls=0, qualidade perfeita)
  - **PARAFUSO original cancelado** (sd_pos=407) — será reimpresso INVERTIDO
  - **STL re-fatiado** via PrusaSlicer CLI (`--rotate-x 180`, `--load config.ini`)
  - **Pipeline unificado** (`pipeline.py`): STL → slice → optimize → analyze → upload → start → watchdog
  - **Klipper Native API** (`klipper_socket.py`): comunicação direta via socket Unix (sem socat)
  - **Watchdog híbrido** (`print_watchdog.py`): OpenCV (spaghetti, stall) + LLM opcional
  - **Regra de ouro V2**: Nenhum GCode imprime sem passar pelo pipeline
  - **Evolução documentada**: Tela da CR-10 SE é método mais confiável para iniciar prints
  - **Processo sequencial documentado** em `docs/PROCESS.md`
  - **Contexto histórico unificado**: SUMMARY.md, PRINT_LOG.md, AGENT_OPERATIONAL_LOG.md

---
*Este arquivo é a fonte de verdade para o histórico do agente. Não editar manualmente, exceto por necessidade crítica.*
