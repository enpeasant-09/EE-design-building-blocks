#!/bin/sh
cd "$(dirname "$0")"; mkdir -p pcb; printf '%s\n' "$@" | xargs -P4 -n1 python3 autolay.py net pcb 2>&1 | grep -v 'NO GND VIA'; python3 chk.py pcb "$@"
