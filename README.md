# Cubic UV All

Apply Cinema 4D’s **Automatic UV → Cubic** mapping to every editable polygon mesh in a scene or just the objects you select. Each mesh gets its own UV layout. You can run the script without opening a Texture View or switching to UV editing mode.

> **Before you run it**, save a copy of your scene. By default, the script processes the entire hierarchy, including objects inside groups and nulls. It replaces existing UVs on **every face** of each eligible mesh, even if you have only a few polygons selected.

## Installation

This version targets **Cinema 4D 2026.4** and uses its built-in Python and BodyPaint modules.

1. Download [cubic_uv_all.py](https://github.com/mazraestudio/cubic-uv-all/blob/main/cubic_uv_all.py) from this repository.
2. In Cinema 4D, open **Extensions → Script Manager**.
3. Choose **File → Open** and select the downloaded Python file.

## First run

1. Select one editable mesh in the Object Manager.
2. Set `ONLY_SELECTED_OBJECTS = True` near the top of the script. This includes children of selected objects, so selecting a null lets you process a whole group.
3. Click **Execute**. Follow progress in the status bar and check the Python Console for the final counts.
4. Inspect the UV layout. To process the entire scene, set `ONLY_SELECTED_OBJECTS = False` and run the script again.

Hold **Esc** to stop after the current mesh finishes. Completed changes stay in the scene. Use **Undo** once to revert the whole run.

## Settings

Edit these values at the top of the script. The script uses its own settings, so changing the Automatic UV panel does not change the script.

| Setting | Default | Effect |
| --- | --- | --- |
| `ONLY_SELECTED_OBJECTS` | `False` | Set to `True` to process selected objects and their descendants. |
| `MAX_POLYGONS` | `150_000` | Skip meshes with more than 150,000 polygons. |
| `MAX_POINTS` | `600_000` | Skip meshes with more than 600,000 points, including unused points. |
| `UV_RESOLUTION` | `1024` | Reference resolution for converting pixel spacing to UV units. |
| `SPACING_PX` | `2` | Gap between UV islands in pixels at the reference resolution. |
| `ALLOW_STRETCH` | `0.0` | Cubic mapping’s **Allow Stretch** value. |
| `PRESERVE_ORIENTATION` | `True` | Enable **Preserve Orientation**. |
| `STRETCH_TO_FIT` | `False` | Enable **Stretch to Fit** when set to `True`. |
| `TWO_D` | `False` | Enable the **2D** option when set to `True`. |

Both size limits apply **per mesh**. Set either limit to `0` to disable that check. Large meshes can take longer and use more memory, so try them individually before raising the limits for a whole scene.

## Why was an object skipped?

In the **Python Console**, look for `Skipped:`. The line immediately above it identifies the object. For example, this mesh exceeded the default polygon limit.

```text
[3/8] Cabinet (182000 faces)
Skipped: over size limit (182000 faces, 92000 points)
```

| Console message | What to check |
| --- | --- |
| `over size limit` | Compare the reported counts with both size limits. Raise only the limit you need. |
| `multiple UVW tags, target ambiguous` | The script cannot choose which UV set to replace. On a copy of the object, keep only the tag you want to remap. |
| `UVW count differs from polygon count` | The UVW tag no longer matches the mesh. Inspect the tag and the mesh topology. |
| `invalid mesh data`, `invalid indices`, or `degenerate face` | Check the mesh for invalid points or zero-area faces. Face indices start at zero. |
| `native Cubic command failed`, `incomplete UV result`, `nonfinite UV`, or `collapsed UV` | Cinema 4D could not generate a usable layout. Inspect the reported face if listed, then try Cubic mapping manually on a copy of the mesh. |

The script checks the mesh and the generated UVs before writing to the object. If a check fails, it leaves that mesh’s UVs untouched and moves on. If mapping succeeds, it updates the existing UVW tag or creates one if needed.

The summary counts only editable polygon objects with at least one face. **Skipped** counts meshes that failed a check. **Remaining** counts meshes left unfinished after cancellation or an unexpected error.

## License

Released under the [MIT License](https://github.com/mazraestudio/cubic-uv-all/blob/main/LICENSE).
