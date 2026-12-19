#!/usr/bin/env bash
# Cross-compile DeskToy.exe (x86_64 Windows) with MinGW-w64.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-build}"
CONFIG="${CONFIG:-Release}"

cmake -S "$ROOT" -B "$ROOT/$BUILD_DIR" \
    -G "${CMAKE_GENERATOR:-Unix Makefiles}" \
    -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/mingw-w64-x86_64.cmake" \
    -DCMAKE_BUILD_TYPE="$CONFIG"

cmake --build "$ROOT/$BUILD_DIR" --parallel "$(nproc)"

EXE="$ROOT/$BUILD_DIR/DeskToy.exe"
echo
echo "Built: $EXE"
x86_64-w64-mingw32-objdump -f "$EXE" | grep -E "file format|architecture"
echo
echo "Linked DLLs:"
x86_64-w64-mingw32-objdump -p "$EXE" | grep -i "DLL Name" || true
