#!/bin/bash
# Compila o farejador 93C66 e gera uf2/farejador-93c66.uf2 (ferramentas em ~/tools/pico)
set -e
T="$HOME/tools/pico"
export PATH="$T/arm/bin:$T/cmake/cmake-4.4.5-windows-x86_64/bin:$T/ninja:$PATH"
export PICO_SDK_PATH="$T/pico-sdk"
PY="${PYTHON:-C:/Program Files/KiCad/10.0/bin/python.exe}"
[ -x "$PY" ] || PY="$LOCALAPPDATA/Programs/KiCad/10.0/bin/python.exe"
HERE="$(cd "$(dirname "$0")" && pwd)"
B="$HERE/build"
mkdir -p "$HERE/uf2"
cmake -S "$HERE" -B "$B" -G Ninja -DCMAKE_BUILD_TYPE=Release -DPICO_BOARD=pico \
      -DPICO_NO_PICOTOOL=1 -Dpioasm_DIR="$T/sdk-tools/pioasm" -DPython3_EXECUTABLE="$PY" >"$B.log" 2>&1 \
    || { cat "$B.log"; exit 1; }
cmake --build "$B" 2>&1 | tail -n 15
"$PY" "$HERE/tools/bin2uf2.py" "$B/farejador-93c66.bin" "$HERE/uf2/farejador-93c66.uf2" < /dev/null
