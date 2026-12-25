#!/bin/bash
# A pretend printer for the tests. It never prints; macOS keeps each job in its queue, where a test can look at it.
# Usage: packaging/test_printer.sh NAME
set -euo pipefail
model=$(lpinfo -m | grep -i 'generic.*\(ppd\|postscript\)' | grep -iv 'pcl' | head -1 | cut -d' ' -f1)
[ -n "$model" ] || { echo "no generic printer model:"; lpinfo -m | head -20; exit 1; }
sudo lpadmin -p "$1" -E -v ipp://localhost:9/none -m "$model" -o printer-is-shared=false 2>&1 | grep -v deprecated || true
sudo lpadmin -p "$1" -o Option1=True -o Duplexer=True -o OptionDuplex=True 2>/dev/null || true
sudo cupsdisable "$1"
sudo cupsaccept "$1"
lpadmin -d "$1" 2>/dev/null || sudo lpadmin -d "$1"
lpstat -p "$1"
lpoptions -p "$1" -l | grep -i 'duplex\|pagesize\|color' | cut -c1-200 || true
