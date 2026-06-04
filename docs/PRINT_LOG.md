# Print Log — CR-10 SE

## Sessão Atual (Junho 2026) — Suporte de Câmera

**Peças:** BASE → CLIPS → PARAFUSO (invertido)  
**Filamento:** PLA genérico (All-25082021)  
**Fatiador:** PrusaSlicer 2.9.5  
**Pipeline:** quality_pipeline.py V1  
**Watchdog:** print_watchdog.py (OpenCV + LLM opcional)

### BASE_OTIMIZADO.gcode
| Parâmetro | Valor |
|-----------|-------|
| **Data** | 2026-06-03 |
| **Duração** | ~72 minutos |
| **Temperatura** | 215°C bico / 60°C mesa |
| **Suportes** | Sim (tree) |
| **Brim** | Sim |
| **Linhas GCode** | 21.977 |
| **Tamanho** | 576 KB |
| **Iniciado por** | Tela da impressora |
| **Stalls** | 0 |
| **Status** | ✅ **90%** — última camada com ninho de filamento no centro |
| **Watchdog** | ❌ Não monitorado |

**Problemas:** Última camada (~10% da superfície) não aderiu — possivelmente falta de filamento no final do rolo ou obstrução parcial.

### CLIPS_OTIMIZADO.gcode
| Parâmetro | Valor |
|-----------|-------|
| **Data** | 2026-06-03 |
| **Duração** | ~8min 51s |
| **Temperatura** | 215°C bico / 60°C mesa |
| **Suportes** | Não |
| **Brim** | Não |
| **Linhas GCode** | 1.921 |
| **Tamanho** | 49 KB |
| **Iniciado por** | Tela da impressora |
| **Stalls** | 0 |
| **PTFE** | ✅ Novo (trocado antes) |
| **Status** | ✅ **IMPRESSO — Sem falhas** |

**Observações:** PTFE novo resolveu entupimentos. Temperatura estável durante todo o print.

### PARAFUSO_OTIMIZADO.gcode (ORIGINAL — CANCELADO)
| Parâmetro | Valor |
|-----------|-------|
| **Data** | 2026-06-03 |
| **Duração** | Cancelado em ~3s (sd_pos=407) |
| **Temperatura** | 215°C bico / 60°C mesa |
| **Status** | ❌ **CANCELADO** — será reimpresso INVERTIDO |

**Motivo:** Necessitava suportes na orientação original. Invertendo (base na mesa, rosca p/cima) elimina suportes.

### PARAFUSO_INVERTIDO_OTIMIZADO.gcode (NOVO)
| Parâmetro | Valor |
|-----------|-------|
| **Data** | 2026-06-03 (fatiado + impresso) |
| **Fatiador** | PrusaSlicer 2.9.5 CLI (`--rotate-x 180`) |
| **Temperatura** | 215°C bico / 60°C mesa |
| **Suportes** | ❌ Desnecessário (invertido) |
| **Brim** | Sim (8mm) |
| **Linhas GCode** | 13.477 |
| **Tamanho** | 369 KB (otimizado: 370 KB) |
| **Otimizações** | BED_MESH_CALIBRATE, SET_PRESSURE_ADVANCE, temp fix |
| **STL fonte** | `cr-10-se-_-screw-14-20.stl` (Downloads) |
| **Duração** | ~60min (3.608s Klipper time) |
| **Stalls** | 0 |
| **Watchdog** | ❌ **NÃO MONITORADO** (background falhou - executar em terminal visível) |
| **Pós-análise** | ✅ Manual (análise salva em `/analises/`) |
| **Status** | ✅ **IMPRESSO** — aguardando inspeção visual |

**Observações pós-impressão:**
- Pipeline de qualidade preparado mas watchdog não funcionou em background (Start-Process)
- Snapshot pós-impressão capturado: `monitor/pos_print_20260603_222240.jpg`
- Watchdog corrigido (indentação de try/except) para próximas impressões
- **Importante:** watchdog deve rodar em terminal VISÍVEL, não em background

---

## Histórico Completo

### 2026-05-26 — Case de Controle de Água
| Arquivo | Resultado |
|---------|-----------|
| `Case_Externo_OTIMIZADO.gcode` | ❌ Entupiu (PTFE 240°C) |
| `Cubo_PLA_10m1s.gcode` | ✅ Teste OK |
| `Cubo_PLA_13m20s.gcode` | ✅ Teste OK |

### 2026-05-27 — Testes de Calibração
| Arquivo | Resultado |
|---------|-----------|
| `flow_test.gcode` | ✅ OK |
| `pa_calibration.gcode` | ✅ Executado |
| `PID_Tune_Hotend_220C.gcode` | ✅ Executado |

### 2026-05-29 — Calibração Final
| Arquivo | Resultado |
|---------|-----------|
| `All-25082021.stl_6_PLA_33m10s.gcode` | ❌ Entupiu |
| `Teste_Calibracao_PLA_22m46s.gcode` | ❌ Entupiu |
| `PID_Tune_Hotend_NoFan.gcode` | ✅ Executado |
| `Encanamento.stl_PLA_3h43m48s.gcode` | ❌ Não finalizado |

---

## Problemas Recorrentes

### Entupimento por PTFE Degradado
- **Causa raiz:** `variable_default_extruder_temp: 240` no `gcode_macro.cfg`
- **Efeito:** 240°C por várias horas degradou o PTFE tube interno
- **Sintomas:** Extrusão para após 10-30min, motor pulando, cold pull necessário
- **Correção:** `default_extruder_temp` alterado para 215°C (permanente)
- **Situação:** PTFE tube invertido (lado menos danificado para baixo), fio soldado

### Filamento Quebradiço
- **Causa:** Umidade no PLA
- **Solução:** Secar a 50°C por 4-6h
- **Sintoma:** Filamento parte sozinho na entrada do PTFE

### Adesão de Primeira Camada
- **Causa:** Mesa desnivelada ou filamento úmido
- **Correção:** `BED_MESH_CALIBRATE` no início de cada GCode
- **Status:** Resolvido com calibração automática
