# ZIRI cloud Blender workbench

The goal is interactive model → inspect image → correct → save loops without installing anything on the user's PC. This is a new workbench, not another city render or game release.

## Codex Cloud (browser)

Create a private cloud environment connected to this repository. Ask Codex to run `bash cloud-blender/setup.sh` during environment setup, enable only the network destinations needed for package and asset downloads, then publish the environment. During each task, run the launcher inside the same cloud machine. Blender's bridge stays on localhost; never forward port 9876 or publish it without authentication.

For an MCP-capable Codex executor in the same environment, configure STDIO to launch `bash /absolute/path/to/repo/cloud-blender/start-mcp.sh`. If the selected cloud surface cannot attach local STDIO servers, use the direct Blender executable and inspect its generated renders in the task. Do not claim MCP integration is active without a tool call. Use `python3 cloud-blender/smoke.py` to test the bridge independently of Codex.

No API keys are needed for the connection test. Optional external 3D services may incur costs; do not activate them without approval.

## Production rule

Keep the existing Godot game and previous art files untouched until a new city is visually reviewed. Use the user's city concept as the reference: real geometry, layered hillside settlement, true vaulted gate, textured buildings, market, olive trees and mountain depth. Review camera match, close-ups and alternate views in Blender before exporting. Save modular .blend sources and separate approved meshes, never a flat projection masquerading as a world.

Do not describe a technical test image as the new city. The GitHub workflow validates the connection, edit, save and viewport response only.
