#!/bin/sh
# usage: check.sh NAMES...  (annotated twins in twin/)
cd "$(dirname "$0")"; mkdir -p net erc svg
one(){ n=$1; kicad-cli sch export netlist --format kicadxml -o net/$n.xml twin/$n.kicad_sch >/dev/null 2>&1 || echo "NETFAIL $n"; kicad-cli sch erc --format json --severity-all -o erc/$n.json twin/$n.kicad_sch >/dev/null 2>&1; kicad-cli sch export pdf -n -e -o svg/$n.pdf twin/$n.kicad_sch >/dev/null 2>&1; }
for n in "$@"; do one $n & c=$((c+1)); [ $((c%4)) = 0 ] && wait; done; wait
