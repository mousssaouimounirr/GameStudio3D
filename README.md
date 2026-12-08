# ZIRI — Rise of the Zenata

Windows-first third-person historical-fiction RPG. Initial playable slice: a fictional eastern Maghreb fortified settlement, not a reconstruction of a documented site.

## Controls
WASD or arrows: move; mouse: orbit; Shift: sprint; Space: jump; E: interact; Esc: release mouse.

## Pipeline
Blender 4.5 LTS generates GLB resources, Godot 4.4.1 builds Windows, Android optional. CI creates a preview when possible.

## Assets
- MakeHuman base mesh (CC0), used for the facial surface only: https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md
- Poly Haven PBR materials (CC0): https://polyhaven.com/license
- Architecture, terrain and clothing: original procedural meshes. External textures have procedural fallbacks; inspect CI logs for provenance.
- Current character uses articulated prototype limbs, not a production-quality rig or motion capture.

## Scope
First artistic iteration, no combat, horses, conquest or city management yet. Historical research and art refinement ongoing.

## Technical recovery
Default renderer is Compatibility (OpenGL) to match the verified preview. High-quality Forward+ can be selected explicitly for diagnostics, but Windows Vulkan support has not been verified. This is a technical recovery only, not an approved artistic release.
