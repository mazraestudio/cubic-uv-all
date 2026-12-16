"""Cinema 4D 2026.4 | Script Manager | Automatic UV - Cubic.
Maps all faces per editable mesh. Back up your scene before first use.
Esc stops between objects. See the Python Console for details.
"""
import math
import time
import c4d
from c4d.modules import bodypaint

ONLY_SELECTED_OBJECTS = False  # True includes descendants of selected objects
MAX_POLYGONS = 150_000         # Per mesh. Set to 0 to disable this precaution.
MAX_POINTS = 600_000           # Same for points, including unused points.
UV_RESOLUTION = 1024
SPACING_PX = 2
ALLOW_STRETCH = 0.0
PRESERVE_ORIENTATION = True
STRETCH_TO_FIT = False
TWO_D = False


def objects(doc):
    if ONLY_SELECTED_OBJECTS:
        yield from doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_CHILDREN)
        return
    node = doc.GetFirstObject()
    while node:
        yield node
        child = node.GetDown()
        if child:
            node = child
            continue
        while node and not node.GetNext():
            node = node.GetUp()
        if node:
            node = node.GetNext()


def settings():
    if UV_RESOLUTION <= 0 or not 0 <= SPACING_PX < UV_RESOLUTION:
        raise ValueError("Check resolution and pixel spacing.")
    bc = c4d.BaseContainer()
    bc[c4d.OPTIMALMAPPING_PRESERVEORIENTATION] = PRESERVE_ORIENTATION
    bc[c4d.OPTIMALMAPPING_STRETCHTOFIT] = STRETCH_TO_FIT
    bc[c4d.OPTIMALMAPPING_TWOD] = TWO_D
    bc[c4d.OPTIMALMAPPING_AREAFAK] = float(ALLOW_STRETCH)
    bc[c4d.OPTIMALMAPPING_RELAXCOUNT] = 0
    bc[c4d.OPTIMALMAPPING_SPACING] = SPACING_PX / float(UV_RESOLUTION)
    return bc


def finite(v):
    return math.isfinite(v.x) and math.isfinite(v.y) and math.isfinite(v.z)


def calculate(obj, bc):
    n, m = obj.GetPolygonCount(), obj.GetPointCount()
    if (MAX_POLYGONS and n > MAX_POLYGONS) or (MAX_POINTS and m > MAX_POINTS):
        raise ValueError("over size limit ({} faces, {} points)".format(n, m))
    tag = obj.GetTag(c4d.Tuvw)
    if tag is not None:
        if obj.GetTag(c4d.Tuvw, 1) is not None:
            raise ValueError("multiple UVW tags, target ambiguous")
        if tag.GetDataCount() != n:
            raise ValueError("UVW count differs from polygon count")
    pts, faces = obj.GetAllPoints(), obj.GetAllPolygons()
    if len(pts) != m or len(faces) != n or not all(map(finite, pts)):
        raise ValueError("invalid mesh data")
    for i, f in enumerate(faces):
        ids = (f.a, f.b, f.c) if f.c == f.d else (f.a, f.b, f.c, f.d)
        if min(ids) < 0 or max(ids) >= m or len(set(ids)) != len(ids):
            raise ValueError("invalid indices on face {}".format(i))
        a, b, c, d = pts[f.a], pts[f.b], pts[f.c], pts[f.d]
        normal = (c - a).Cross(d - b)
        if not finite(normal) or normal.GetSquaredLength() == 0:
            raise ValueError("degenerate face {}".format(i))

    # Independent arrays and selections. No active UV set or texture window.
    selected = c4d.BaseSelect()
    selected.SelectAll(n - 1)
    if selected.GetCount() != n:
        raise RuntimeError("could not select all faces")
    uv = [dict(a=c4d.Vector(), b=c4d.Vector(), c=c4d.Vector(), d=c4d.Vector())
          for _ in range(n)]
    if not bodypaint.CallUVCommand(pts, m, faces, n, uv, selected,
                                   c4d.BaseSelect(), obj, c4d.Muvpolygons,
                                   c4d.UVCOMMAND_OPTIMALCUBICMAPPING, bc):
        raise ValueError("native Cubic command failed")
    if len(uv) != n:
        raise ValueError("incomplete UV result")
    for i, row in enumerate(uv):
        a, b, c, d = row["a"], row["b"], row["c"], row["d"]
        if not all(map(finite, (a, b, c, d))):
            raise ValueError("nonfinite UV on face {}".format(i))
        end = c if faces[i].c == faces[i].d else d
        if (c.x-a.x)*(end.y-b.y) == (c.y-a.y)*(end.x-b.x):
            raise ValueError("collapsed UV on face {}".format(i))
    return tag, uv


def commit(doc, obj, tag, uv):
    new = tag is None
    if new:
        tag = c4d.UVWTag(len(uv))
    elif not doc.AddUndo(c4d.UNDOTYPE_CHANGE, tag):
        raise RuntimeError("could not register UV undo")
    for i, row in enumerate(uv):
        tag.SetSlow(i, row["a"], row["b"], row["c"], row["d"])
    if new:
        obj.InsertTag(tag)
        if not doc.AddUndo(c4d.UNDOTYPE_NEWOBJ, tag):
            tag.Remove()
            raise RuntimeError("could not register new tag undo")
    tag.Message(c4d.MSG_UPDATE)
    obj.Message(c4d.MSG_UPDATE)


def escape():
    state = c4d.BaseContainer()
    return (c4d.gui.GetInputState(c4d.BFM_INPUT_KEYBOARD, c4d.KEY_ESC, state)
            and state.GetInt32(c4d.BFM_INPUT_VALUE))


def main():
    doc = c4d.documents.GetActiveDocument()
    if doc is None:
        return
    bc = settings()
    targets = [o for o in objects(doc)
               if o.GetType() == c4d.Opolygon and o.GetPolygonCount()]
    if not targets:
        c4d.gui.MessageDialog("No editable polygon meshes found.")
        return
    c4d.StopAllThreads()
    if not doc.StartUndo():
        raise RuntimeError("Unable to start undo")
    done = skipped = 0
    reason = "Finished"
    update = 0
    try:
        for i, obj in enumerate(targets):
            if escape():
                reason = "Cancelled"
                break
            start = time.monotonic()
            label = "[{}/{}] {} ({} faces)".format(
                i+1, len(targets), obj.GetName(), obj.GetPolygonCount())
            if start >= update:
                c4d.StatusSetText("Cubic UV " + label)
                c4d.StatusSetBar(100*i//len(targets))
                update = start + 0.15
            print(label)
            try:
                tag, uv = calculate(obj, bc)
            except ValueError as exc:
                print("Skipped:", exc)
                skipped += 1
                continue
            commit(doc, obj, tag, uv)
            del uv
            done += 1
            elapsed = time.monotonic() - start
            if elapsed >= 1:
                print("Mapping took {:.2f} seconds".format(elapsed))
    except Exception:
        reason = "Stopped on error. Use Undo to revert this run"
        import traceback
        traceback.print_exc()
    finally:
        doc.EndUndo()
        c4d.StatusClear()
        c4d.EventAdd()
    msg = "{}. Mapped {}, skipped {}, remaining {}.".format(
        reason, done, skipped, len(targets)-done-skipped)
    print(msg)
    if skipped or reason != "Finished":
        c4d.gui.MessageDialog(msg + "\nSee Python Console for details.")


if __name__ == "__main__":
    main()
