#!/bin/bash
# Run the gf180mcuD KLayout DRC deck on one of the designs in this directory.
#
#   ./common/run_klayout_drc.sh error_amplifier_N_input_v1 [feol|beol|full]
#
# This exists because CACE cannot drive KLayout DRC for gf180. Its
# parameter_klayout_drc.py only knows how to locate a deck for sky130 and
# ihp-sg13g2; for any other PDK it leaves drc_script_path unset and raises a
# TypeError. Passing an explicit drc_script_path would mean writing an absolute
# path into the datasheets, which does not survive a different PDK_ROOT -- the
# same portability problem that made three schematics netlist a different
# project. Magic DRC still runs inside CACE and gives a DRC verdict there; this
# script adds the full vendor sign-off deck on top.
#
# The deck is invoked directly rather than through a wrapper .drc: KLayout runs a
# DRC script with instance_eval on its DRC engine, and the deck loads its own
# rule sub-decks in a way that does not survive being evaluated from another
# script.
set -euo pipefail

design="${1:-}"
mode="${2:-full}"

if [ -z "$design" ]; then
    echo "usage: $0 <design-directory> [feol|beol|full]" >&2
    exit 1
fi

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pdk_root="${PDK_ROOT:-/foss/pdks}"
pdk="${PDK:-gf180mcuD}"
deck="$pdk_root/$pdk/libs.tech/klayout/tech/drc/gf180mcu.drc"
layout="$here/../$design/gds/$design.gds"
report="$here/../$design/gds/${design}_klayout_drc_${mode}.lyrdb"

for path in "$deck" "$layout"; do
    if [ ! -f "$path" ]; then
        echo "not found: $path" >&2
        exit 1
    fi
done

case "$mode" in
    feol) switches=(-rd feol=true) ;;
    beol) switches=(-rd beol=true) ;;
    full) switches=(-rd feol=true -rd beol=true -rd offgrid=true) ;;
    *) echo "mode must be feol, beol or full" >&2; exit 1 ;;
esac

echo "running $mode DRC on $design"
klayout -b -r "$deck" -rd input="$layout" -rd report="$report" "${switches[@]}" \
    | tail -1

violations=$(grep -c "<item>" "$report" || true)
echo "violations: $violations"
echo "report: $report"

[ "$violations" -eq 0 ]
