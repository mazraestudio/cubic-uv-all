"""
Cinema 4D 2025 - Script Manager script
Applies the "Cubic" Automatic UV mapping to every polygon object in the scene,
matching the exact result of using the Automatic UV panel manually.

Usage:
    1. Open Cinema 4D.
    2. Extensions > Script Manager (or Shift+F1).
    3. Paste this in, or File > Open... this .py file.
    4. Adjust the CONFIG block below if needed.
    5. Press "Execute".
"""

import c4d
from c4d.modules import bodypaint


# ----------------------------------------------------------------------
# CONFIG - mirrors the "Automatic UV" panel (Cubic mode). Edit these to
# match whatever you have set in the panel; they must match for the
# script's result to match a manual click exactly.
# ----------------------------------------------------------------------
ONLY_SELECTED_OBJECTS = False   # True = only process currently selected objects
UV_RESOLUTION = 1024            # Panel "Resolution" (used to convert Spacing px -> UV fraction)
SPACING_PX = 2                  # Panel "Spacing (px)"
ALLOW_STRETCH = 0.0             # Panel "Allow Stretch" -> OPTIMALMAPPING_AREAFAK
PRESERVE_ORIENTATION = True     # Panel "Preserve Orientation" checkbox
STRETCH_TO_FIT = False          # Panel "Stretch to Fit" checkbox
TWO_D = False                   # Panel "2D" checkbox
NEW_TEXTURE_VIEW_CMD = 170103   # "New Texture View" command ID
# ----------------------------------------------------------------------


def get_all_objects(doc):
    """Recursively collect every object in the document hierarchy."""
    objs = []

    def recurse(op):
        while op:
            objs.append(op)
            recurse(op.GetDown())
            op = op.GetNext()

    recurse(doc.GetFirstObject())
    return objs


def build_uv_settings():
    """Build the BaseContainer of mapping settings once, reused for every object."""
    settings = c4d.BaseContainer()
    settings[c4d.OPTIMALMAPPING_PRESERVEORIENTATION] = PRESERVE_ORIENTATION
    settings[c4d.OPTIMALMAPPING_STRETCHTOFIT] = STRETCH_TO_FIT
    settings[c4d.OPTIMALMAPPING_TWOD] = TWO_D
    settings[c4d.OPTIMALMAPPING_AREAFAK] = ALLOW_STRETCH
    settings[c4d.OPTIMALMAPPING_RELAXCOUNT] = 0
    settings[c4d.OPTIMALMAPPING_SPACING] = SPACING_PX / float(UV_RESOLUTION)
    return settings


def ensure_uv_edit_context(doc, seed_obj):
    """Make sure the document is in a UV editing mode and a Texture View
    is open, both required for GetActiveUVSet() to work.

    GetActiveUVSet() needs an active polygon object (with a UVW tag) to
    attach to, so `seed_obj` is selected first.
    """
    doc.SetActiveObject(seed_obj, c4d.SELECTION_NEW)
    c4d.EventAdd()

    if doc.GetMode() not in (c4d.Muvpoints, c4d.Muvpolygons):
        doc.SetMode(c4d.Muvpolygons)

    handle = bodypaint.GetActiveUVSet(doc, c4d.GETACTIVEUVSET_ALL)
    if handle is None:
        c4d.CallCommand(NEW_TEXTURE_VIEW_CMD)
        c4d.EventAdd()
        if c4d.API_VERSION >= 22000:
            bodypaint.UpdateMeshUV(False)
        handle = bodypaint.GetActiveUVSet(doc, c4d.GETACTIVEUVSET_ALL)

    if handle is not None:
        bodypaint.FreeActiveUVSet(handle)
    return handle is not None


def apply_cubic_uv(doc, obj, settings):
    """Apply Cubic Optimal Mapping to a single polygon object."""
    doc.SetActiveObject(obj, c4d.SELECTION_NEW)
    c4d.EventAdd()

    handle = bodypaint.GetActiveUVSet(doc, c4d.GETACTIVEUVSET_ALL)
    if handle is None:
        print("  -> Could not get active UV set for '{}'".format(obj.GetName()))
        return False

    uvw = handle.GetUVW()
    if uvw is None:
        print("  -> Could not retrieve UVW data for '{}'".format(obj.GetName()))
        bodypaint.FreeActiveUVSet(handle)
        return False

    try:
        res = bodypaint.CallUVCommand(
            handle.GetPoints(),
            handle.GetPointCount(),
            handle.GetPolys(),
            handle.GetPolyCount(),
            uvw,
            handle.GetPolySel(),
            handle.GetUVPointSel(),
            obj,
            handle.GetMode(),
            c4d.UVCOMMAND_OPTIMALCUBICMAPPING,
            settings,
        )

        if not res:
            print("  -> CallUVCommand failed for '{}'".format(obj.GetName()))
            return False

        if not handle.SetUVWFromTextureView(uvw, True, True, True):
            print("  -> Failed to write UVW back for '{}'".format(obj.GetName()))
            return False

        return True
    finally:
        bodypaint.FreeActiveUVSet(handle)


def ensure_uvw_tags(doc, polygon_objects):
    """Ensure every object has a UVW tag before UV context is requested."""
    for obj in polygon_objects:
        uvw_tag = obj.GetTag(c4d.Tuvw)
        if uvw_tag is None:
            uvw_tag = c4d.UVWTag(obj.GetPolygonCount())
            obj.InsertTag(uvw_tag)
            doc.AddUndo(c4d.UNDOTYPE_NEW, uvw_tag)
        else:
            doc.AddUndo(c4d.UNDOTYPE_CHANGE, uvw_tag)


def main():
    doc = c4d.documents.GetActiveDocument()
    if doc is None:
        c4d.gui.MessageDialog("No active document.")
        return

    if ONLY_SELECTED_OBJECTS:
        candidates = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_CHILDREN)
    else:
        candidates = get_all_objects(doc)

    polygon_objects = [obj for obj in candidates if obj.GetType() == c4d.Opolygon and obj.GetPolygonCount() > 0]

    if not polygon_objects:
        c4d.gui.MessageDialog("No eligible polygon objects found.")
        return

    doc.StartUndo()
    undo_open = True

    try:
        ensure_uvw_tags(doc, polygon_objects)
        c4d.EventAdd()

        if not ensure_uv_edit_context(doc, polygon_objects[0]):
            c4d.gui.MessageDialog(
                "Could not initialize UV editing context. "
                "Try manually opening a Texture View once, then re-run."
            )
            return

        settings = build_uv_settings()  # built once, reused for every object

        total = len(polygon_objects)
        success_count = 0
        fail_count = 0

        c4d.StatusSetSpin()
        for i, obj in enumerate(polygon_objects):
            c4d.StatusSetBar(int((i / float(total)) * 100))
            c4d.StatusSetText("Cubic UV mapping: {}".format(obj.GetName()))

            if apply_cubic_uv(doc, obj, settings):
                success_count += 1
            else:
                fail_count += 1

        c4d.StatusClear()

        doc.EndUndo()
        undo_open = False
        c4d.EventAdd()

        print(
            "Cubic UV mapping complete: {} succeeded, {} failed (of {} polygon objects)".format(
                success_count, fail_count, total
            )
        )

    finally:
        if undo_open:
            doc.EndUndo()
            c4d.EventAdd()


if __name__ == "__main__":
    main()
