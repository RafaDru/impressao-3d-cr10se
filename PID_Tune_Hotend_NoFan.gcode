8 ¨ç-iÚ ©b¦—«¾&’Hq1yË­jwhm«ëî²¿İjÖ¿¦¸§µêİjÖ¿ÊzÏÏ 4îáèµéİ6Z(uí¿uëÿée; PID_TUNE_HOTEND_NO_FAN.gcode
; Recalibra o PID do hotend SEM ventoinha (para evitar verify_heater error)
; DuraÃ§Ã£o estimada: ~8 minutos

G28 ; Home all axes
G90 ; Absolute positioning
G1 X110 Y110 Z50 F3000 ; Move to center, raise Z

; Make sure fan is OFF
M107

; Start PID calibration at 220C without fan
PID_CALIBRATE HEATER=extruder TARGET=220

; After PID tune completes, Klipper will auto-save
M104 S0

------WebKitFormBoundaryylSE7Hh8p8BpzfhB--
