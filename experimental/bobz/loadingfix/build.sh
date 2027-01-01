#!/bin/sh
# fl26perf.dll (LoadingFix): zig 0.15.2 is what the shipped DLL was built with.
# usage: ZIG=/path/to/zig.exe sh build.sh [out/fl26perf.dll]
cd "$(dirname "$0")" || exit 1
"${ZIG:-zig}" cc -target x86_64-windows-gnu -O3 -Wall -Wextra -shared -o "${1:-sider/fl26perf.dll}" fl26perf.c
