# game-models

## Low-poly player

A static, low-poly adventurer with a faceted silhouette, layered clothing,
leather equipment, and a small set of materials. The editable Blender scene
includes a separate studio setup for the preview; the game export contains
only the character.

![Low-poly player studio render](player/player-preview.png)

- [Blender scene](player/player.blend)
- [Game-ready glTF binary](player/player.glb)

The character is approximately 1.86 metres tall, with its feet at the origin.
In Blender it faces +Y with Z up; the glTF export uses the standard Y-up
conversion and faces -Z. It is composed of overlapping, named mesh pieces and
has no rig, animations, or textures. Materials use solid PBR colors.

To regenerate the scene, export, and preview, run with Blender 4.0 or later:

```sh
blender --background --python-exit-code 1 --python player/create_player.py
```

This overwrites the three generated files in `player/`. Blender's glTF exporter
and its NumPy dependency must be available.