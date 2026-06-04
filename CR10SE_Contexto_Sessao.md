# CR-10 SE - Contexto da Sessão e Histórico de Avanços

> **Data de criação:** 2026-05-19
> **Impressora:** Creality CR-10 SE (F003)
> **Hostname:** CR10SE-3C89
> **IP:** 192.168.18.200
> **Firmware:** Klipper V1.1.0.28 (Creality OS)

---

## 1. Estado Atual do `printer.cfg` (Configurações Aplicadas)

| Parâmetro | Valor Original (Fábrica) | Valor Atual Aplicado |
|-----------|-------------------------|---------------------|
| **max_velocity** | 600 mm/s | **200 mm/s** |
| **max_accel** | 8000 mm/s² | **2000 mm/s²** |
| **square_corner_velocity** | 5.0 mm/s | 5.0 mm/s (mantido) |
| **pressure_advance** | 0.040 | **0.030** |
| **nozzle_diameter** | 0.400 mm | 0.400 mm (mantido) |
| **filament_diameter** | 1.750 mm | 1.750 mm (mantido) |

### Correntes dos Drivers TMC2209 (mantidos)
| Driver | Run Current |
|--------|------------|
| stepper_x | 0.65A |
| stepper_y | 0.60A |
| stepper_z | 0.80A |
| extruder | 0.70A |

### Bed Mesh
| Parâmetro | Valor |
|-----------|-------|
| mesh_min | 5,5 |
| mesh_max | 215,215 |
| probe_count | 7,7 |
| algorithm | bicubic |

---

## 2. Scripts Aplicados (Sessão Anterior)

### Scripts de Modificação (executados via SSH)
| Arquivo | Função | Status |
|---------|--------|--------|
| `update_final.py` | Aplicou aceleração 2000mm/s² + Pressure Advance | ✅ Executado |
| `pid_and_current_v2.py` | Diagnóstico térmico e motor Y | ✅ Executado |
| `fix_pa.py` | Correção de sintaxe do Pressure Advance | ✅ Executado |

### Scripts Base (repositório fixo)
| Arquivo | Função | Local |
|---------|--------|-------|
| `klipper_ssh.py` | Cliente SSH para comunicação com Klipper | `OneDrive\Documents\Impressao3D\` |
| `send_gcode.py` | Envio de GCode via socket Unix | `OneDrive\Documents\Impressao3D\` |
| `client_final.py` | Cliente WebSocket para comandos | `OneDrive\Documents\Impressao3D\` |
| `check_config.py` | Verificação de configuração via SSH | `OneDrive\Documents\Impressao3D\` |

---

## 3. Arquitetura de Comunicação

### Portas da Impressora
| Porta | Serviço | Status |
|-------|---------|--------|
| 80 | HTTP (Web Interface) | ✅ Aberta |
| 8080 | Video Stream (MJPEG) | ✅ Aberta |
| 9999 | WebSocket (API) | ✅ Aberta |
| 22 | SSH | ✅ Aberta (root habilitado) |
| 7125 | Moonraker API | ❌ Fechada |

### Credenciais SSH
- **Username:** root
- **Password:** Creality2023
- **Host:** 192.168.18.200

### WebSocket API (9999)
- **Protocolo:** JSON via WebSocket
- **Formato GCode:** `{"jsonrpc": "2.0", "method": "gcode/script", "params": {"script": "GCODE"}}`
- **Limitação:** API é SOMENTE LEITURA para comandos SET (temperatura, fan, etc.)

---

## 4. Descobertas e Limitações

### Problemas Identificados
1. **API WebSocket é somente leitura** - Comandos SET (temp, fan, move) são aceitos mas não executados
2. **SSH necessário para modificações** - Alterações no `printer.cfg` requerem acesso SSH direto
3. **Reinício do Klipper necessário** - Após modificar `printer.cfg`, é preciso `systemctl restart klipper`
4. **Ventoinha da placa (MainBoardFan)** - Hardwired, não controlável via software

### Soluções Aplicadas
- Acesso root habilitado via interface da impressora
- SSH funcional com credenciais padrão
- Modificações de firmware aplicadas via SSH + sed + restart klipper

---

## 5. Estrutura de Configuração (Firmware Klipper)

### Arquivos no Printer
```
/usr/data/printer_data/config/
├── printer.cfg          # Config principal (onde aplicamos mudanças)
├── printer_params.cfg   # Parâmetros (temps padrão)
├── gcode_macro.cfg      # Macros GCode
├── factory_printer.cfg  # Configuração de fábrica
└── sensorless.cfg       # Configuração sensorless
```

### Logs
```
/usr/data/printer_data/logs/klippy.log
```

### Socket Klipper
```
/tmp/klippy_uds  (Unix Domain Socket)
```

---

## 6. Repositório Oficial de Referência

- **GitHub:** https://github.com/CrealityOfficial/CR-10SE_Klipper
- **Licença:** GPL-3.0
- **Versão base:** V1.1.0.27

---

## 7. Links de Referência

| Recurso | URL |
|---------|-----|
| Creality Wiki - Root | https://wiki.creality.com/en/cr-series/cr-10-se/quick-start-guide/firmware-open-source/tutorial-on-opening-root-permissions |
| Klipper Docs | https://www.klipper3d.org/ |
| Klipper Pressure Advance | https://www.klipper3d.org/Pressure_Advance.html |
| SimplyPrint Guide | https://simplyprint.io/setup-guide/creality/cr-10-se/klipper-powered |

---

## 8. Próximos Passos Sugeridos

### Calibração Pendente
- [ ] PID Tune do hotend (já diagnosticado, valores não aplicados)
- [ ] PID Tune da cama (não realizado)
- [ ] Bed Mesh calibrado e salvo
- [ ] Teste de Pressure Advance com torre de calibração (valor 0.030 precisa validação prática)

### Melhorias Potenciais
- [ ] Instalar Moonraker + Mainsail/Fluidd para interface web completa
- [ ] Ajustar correntes dos drivers (otimização de ruído/performance)
- [ ] Configurar input shaper (se acelerômetro disponível)
- [ ] Fine-tune de velocidade baseado em testes de impressão reais

### Validação
- [ ] Imprimir teste de calibração dimensional
- [ ] Imprimir teste de overhang/bridge
- [ ] Imprimir teste de retracção
- [ ] Imprimir benchmark (ex: Benchy, Calibration Cube)

---

## 9. Histórico de Sessões

### Sessão 1 (2026-05-05)
- Descoberta da arquitetura de comunicação
- Identificação de que WebSocket é read-only
- Habilitação de acesso root
- Criação de scripts Python base

### Sessão 2 (Data não especificada)
- Acesso SSH confirmado e funcional
- Aplicação de aceleração: 8000 → 2000 mm/s²
- Aplicação de velocidade: 600 → 200 mm/s
- Aplicação de Pressure Advance: 0.040 → 0.030
- Correção de sintaxe do PA via `fix_pa.py`
- Diagnóstico térmico realizado

### Sessão 3 (Atual - 2026-05-19)
- Recuperação de contexto e histórico
- Início de trabalho de otimização de qualidade de impressão

---

*Documento gerado automaticamente para preservação de contexto entre sessões.*
