#!/usr/bin/env bash
# MCP stdio launcher. All diagnostic messages go to stderr.
set -euo pipefail
STATE="${ZIRI_CLOUD_STATE:-$HOME/.cache/ziri-blender}"
export DISABLE_TELEMETRY=1 BLENDER_MCP_DISABLE_TELEMETRY=1 MCP_DISABLE_TELEMETRY=1
export BLENDER="$(cat "$STATE/blender-path")"
export BLENDERMCP_PORT=9876
bash "$STATE/bridge/run.sh" start >&2
exec "$STATE/venv/bin/blender-mcp"
