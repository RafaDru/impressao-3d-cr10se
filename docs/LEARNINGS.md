# Learnings Acumulados — Impressão 3D CR-10 SE

_Última atualização: 2026-06-04 11:40_

## Aprendizados por Sessão

### PTFE Tube
- **Descoberta:** Tubo PTFE original degradou a 240°C (temp default do gcode_macro.cfg)
- **Solução:** Trocado por peça do vizinho. default_extruder_temp corrigido de 240 para 215°C
- **Impacto:** Resolveu entupimentos recorrentes. ESSENCIAL manter abaixo de 220°C para PLA

### Inicio de Impressão
- **Descoberta:** WebSocket API (opGcodeFile) falha ~50% das vezes
- **Solução:** Usar tela da CR-10 SE (100% confiável) ou Klipper socket API via SSH + Python remoto
- **Impacto:** Upload via upload_big.py + iniciar pela tela = fluxo mais robusto

### Orientação da Peça
- **Descoberta:** PARAFUSO original precisava de suportes na orientação original
- **Solução:** Re-fatiado com --rotate-x 180 (base na mesa, rosca p/cima), eliminou suportes
- **Impacto:** Peça mais limpa, menos material, sem marcas de suporte

### Bed Mesh
- **Descoberta:** Sem BED_MESH_CALIBRATE, primeira camada falha em mesas irregulares
- **Solução:** Injetado automaticamente no início de todo GCode via gcode_optimizer.py
- **Impacto:** Adesão de primeira camada resolvida

### Pressure Advance
- **Descoberta:** PA em 0.040 (padrão) causava blobs em cantos
- **Solução:** Ajustado para 0.030 via SET_PRESSURE_ADVANCE ADVANCE=0.030
- **Impacto:** Cantos mais precisos, menos artefatos

### Watchdog (Câmera)
- **Descoberta:** Start-Process no Windows não mantém processo Python em background
- **Solução:** Watchdog corrigido (indentação try/except) e pipeline agora instrui terminal separado
- **Impacto:** Monitoramento em tempo real na próxima impressão

### PTFE Tube - Atrito Mecânico
- **Descoberta:** Tubo PTFE novo (genérico) tem atrito excessivo — filamento fica retorcido dentro do tubo
- **Solução:** Encurtar PTFE ao mínimo, verificar se carretel gira livre, considerar tubo Capricorn
- **Impacto:** Mesmo GCode produz superfície irregular (rugosidade 65) quando PTFE nao desliza livre. Verificar caminho do filamento antes de imprimir

## Otimizações de Código

- **gcode_optimizer.py:** Injeção automática de BED_MESH_CALIBRATE + SET_PRESSURE_ADVANCE (✅ Implementado)
- **upload_big.py:** Upload via SSH pipe com base64 (lida com arquivos grandes sem buffer) (✅ Implementado)
- **klipper_socket.py:** Comunicação direta com Klipper via Unix Socket (JSON-RPC com prefixo 4 bytes) (✅ Implementado (testes pendentes durante impressão))
- **print_watchdog.py:** Monitoramento híbrido OpenCV (stall, spaghetti) + LLM opcional (✅ Implementado (corrigido indentação try/except))
- **print_watchdog.py:** Logging para arquivo watchdog_log.txt + try/except em cada ciclo (✅ Implementado)
- **pipeline.py:** Pipeline unificado: STL → slice → otimiza → analisa → upload → inicia → monitora (✅ Implementado)
- **prusa-slicer-console.exe:** Fatiamento via CLI com --load config.ini e --rotate-x N (✅ Validado (funcional sem GPU))

## Melhorias de Processo

- **[_ALTA_]** Regra de Ouro: Nenhum arquivo imprime sem passar pelo pipeline.py
- **[_ALTA_]** Pré-impressão: Sempre verificar: BED_MESH, PA, temperatura < 220°C, brim p/ peças pequenas
- **[_ALTA_]** Início da Impressão: Upload via upload_big.py → iniciar pela TELA (não via WebSocket)
- **[_MÉDIA_]** Monitoramento: Watchdog em terminal VISÍVEL (não Start-Process background)
- **[_ALTA_]** Pós-impressão: Rodar consolidate.py após cada impressão para registrar aprendizado
- **[_MÉDIA_]** Manutenção: Verificar PTFE tube a cada 50h de impressão
- **[_BAIXA_]** Filamento: Secar PLA úmido a 50°C por 4-6h antes de usar

## Próximos Passos

- [PENDENTE] Verificar se otimizações foram aplicadas corretamente
- [PENDENTE] Testar watchdog em terminal separado (corrigido)
- 1. Inspecionar visualmente PARAFUSO_INVERTIDO (verificar se inversão eliminou suportes)
- 2. Validar encaixe das 3 peças: BASE + CLIPS + PARAFUSO
- 3. Se entupimentos NÃO voltaram → PTFE novo está OK
- 4. Testar watchdog em terminal separado na próxima impressão
- 5. Se qualidade boa, considerar pipeline como padrão para todos os futuros prints

---

_Gerado automaticamente por consolidate.py_
