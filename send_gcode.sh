#!/bin/sh
while read line
do
  case "$line" in
    \;*) continue ;;
    "") continue ;;
  esac
  echo "$line" > /tmp/printer
  sleep 0.8
done < /usr/data/printer_data/gcodes/pa_calibration.gcode
