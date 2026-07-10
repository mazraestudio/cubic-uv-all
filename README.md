<p align="center">
  <img src="icons/cubic_uv_all_icon_128.png" width="96" alt="Cubic UV All icon">
</p>

<h1 align="center">Cubic UV All</h1>

<p align="center">
  A Cinema 4D Python script that batch-applies Cubic Automatic UV mapping to every polygon object in the scene.
</p>

---

## What it does

Cinema 4D's **Automatic UV → Cubic** mapping is normally a one-object-at-a-time operation through the UV Manager panel. This script automates it across your entire scene in one click:

- Recursively walks the whole object hierarchy (including children of nulls/groups)
- Adds a UVW tag to any polygon object that doesn't already have one
- Applies Cubic (Optimal Cubic Mapping) UVs to every polygon object
- Shows live progress in the status bar
- Wraps the entire operation in a single undo step

## Requirements

- Cinema 4D 2025 (uses the standard `c4d` / `c4d.modules.bodypaint` Python API, should also work on other recent versions)

## Installation

1. Download [`cubic_uv_all.py`](cubic_uv_all.py) from this repo.
2. In Cinema 4D, go to **Extensions → Script Manager**.
3. **File → Open...** and select `cubic_uv_all.py`, or paste its contents directly into the editor.

## Usage

1. Open the script in the Script Manager.
2. (Optional) Adjust the `CONFIG` block at the top of the file to match your desired settings — see below.
3. Press **Execute**.
4. Check the console for a summary (`X succeeded, Y failed`).

## Configuration

The top of the script has a config block that mirrors the **Automatic UV** panel exactly:

```python
ONLY_SELECTED_OBJECTS = False   # True = only process currently selected objects
UV_RESOLUTION = 1024            # Panel "Resolution" (used to convert Spacing px -> UV fraction)
SPACING_PX = 2                  # Panel "Spacing (px)"
ALLOW_STRETCH = 0.0             # Panel "Allow Stretch"
PRESERVE_ORIENTATION = True     # Panel "Preserve Orientation" checkbox
STRETCH_TO_FIT = False          # Panel "Stretch to Fit" checkbox
TWO_D = False                   # Panel "2D" checkbox
```

To match a manual result exactly, open the **UV Manager → Automatic UV** panel in Cinema 4D, note the values it's using for Cubic mode, and set these constants to match.

## How it works (for the curious)

UV commands in Cinema 4D's Python API don't go through the usual `SendModelingCommand()` pipeline — they require going through `c4d.modules.bodypaint.CallUVCommand()`, which needs an active UV set retrieved via `GetActiveUVSet()`. That in turn requires a Texture View to be open and the document to be in UV editing mode. The script handles all of this setup automatically.

## License

MIT — see [LICENSE](LICENSE).
