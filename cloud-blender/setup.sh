#!/usr/bin/env bash
# Run only in a dedicated Linux cloud development environment.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE="${ZIRI_CLOUD_STATE:-$HOME/.cache/ziri-blender}"
mkdir -p "$STATE"
if [[ $EUID -eq 0 ]]; then SUDO=(); else SUDO=(sudo); fi
"${SUDO[@]}" apt-get update -qq
"${SUDO[@]}" apt-get install -y xvfb xauth libgl1 libgl1-mesa-dri libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libxext6 python3-venv git curl xz-utils
if [[ -x /tmp/blender/blender ]]; then
    BLENDER=/tmp/blender/blender
elif [[ -x "$STATE/blender/blender" ]]; then
    BLENDER="$STATE/blender/blender"
else
    archive="$STATE/blender.tar.xz"
    ok=0
    for host in https://download.blender.org/release/Blender4.5 https://mirror.blender.org/release/Blender4.5 https://mirror.nju.edu.cn/blender/release/Blender4.5; do
        if curl -fL --retry 2 --connect-timeout 15 --max-time 300 "$host/blender-4.5.3-linux-x64.tar.xz" -o "$archive" && xz -t "$archive"; then ok=1; break; fi
    done
    test "$ok" = 1
    mkdir -p "$STATE/blender"
    tar -xJf "$archive" -C "$STATE/blender" --strip-components=1
    rm -f "$archive"
    BLENDER="$STATE/blender/blender"
fi
"$BLENDER" -b --python-exit-code 1 --python-expr 'import bpy; assert bpy.app.version == (4,5,3), bpy.app.version'
REV=ae010efa2a3f3d799ef1074d7cd3d9a7f36a0118
if [[ ! -d "$STATE/bridge/.git" ]]; then
    git clone https://github.com/digitable-lol/blender-mcp.git "$STATE/bridge"
fi
git -C "$STATE/bridge" fetch origin "$REV"
git -C "$STATE/bridge" checkout --detach "$REV"
# Pin the matching MCP server from the fork's documented configuration.
python3 -m venv "$STATE/venv"
"$STATE/venv/bin/pip" install 'blender-mcp==1.6.4' 'mcp>=1.8,<2'
"$STATE/venv/bin/pip" check
"$STATE/venv/bin/python" -c 'from mcp.server.fastmcp import FastMCP; from importlib.metadata import version; print("Compatible MCP SDK:", version("mcp"))'
printf '%s\n' "$BLENDER" > "$STATE/blender-path"
echo "Setup complete. Start or test with bash cloud-blender/start-mcp.sh."
