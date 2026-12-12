#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python3 source/build.py "${1:-$HOME/Library/Fonts/NotoSans-VariableFont_wdth,wght.ttf}"
