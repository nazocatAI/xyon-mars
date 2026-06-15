# xyon_import_stl.py — Import user's STL rocket model, replace procedural geometry.
import bpy, math, os

STL_PATH = "/Users/sou/Downloads/rocket 3d model.stl"
MAT_SILVER = "XYON_Silver"
MAT_DARK   = "XYON_Dark"
MAT_NOZZLE = "XYON_Nozzle"

def _del_children_by_prefix(parent_name, prefixes):
    p = bpy.data.objects.get(parent_name)
    if not p: return
    for c in list(p.children):
        if any(c.name.startswith(pre) for pre in prefixes):
            bpy.data.objects.remove(c, do_unlink=True)

def import_stl():
    rocket = bpy.data.objects.get("Rocket")
    if not rocket:
        print("[stl] ERROR: no Rocket EMPTY found"); return

    # ── Step 1: purge old procedural rocket geometry ───────────────
    print("[stl] purging old procedural mesh children...")
    _del_children_by_prefix("Rocket", ("XLM_", "Rocket_Eng", "円柱", "Leg_"))

    # Also clean orphan meshes
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

    # ── Step 2: import STL ─────────────────────────────────────────
    print(f"[stl] importing {STL_PATH}...")
    bpy.ops.wm.stl_import(filepath=STL_PATH)
    imported = bpy.context.selected_objects
    if not imported:
        print("[stl] ERROR: STL import produced no objects"); return
    print(f"[stl] imported {len(imported)} object(s)")

    # ── Step 3: combine into single mesh if multiple ──────────────
    if len(imported) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in imported: o.select_set(True)
        bpy.context.view_layer.objects.active = imported[0]
        bpy.ops.object.join()
        imported = [bpy.context.active_object]

    rocket_mesh = imported[0]
    rocket_mesh.name = "XYON_Locket_Body"
    print(f"[stl] mesh: {rocket_mesh.name}")
    print(f"  vertices: {len(rocket_mesh.data.vertices)}")
    print(f"  polygons: {len(rocket_mesh.data.polygons)}")
    print(f"  dimensions: {tuple(round(d, 2) for d in rocket_mesh.dimensions)}")

    # ── Step 4: normalize scale + orientation ─────────────────────
    # Target: ~12 units tall (matching scene scale, ~122m at 1u=10m)
    h = max(rocket_mesh.dimensions)
    if h > 0:
        scale = 12.0 / h
        rocket_mesh.scale = (scale, scale, scale)
        bpy.context.view_layer.objects.active = rocket_mesh
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        print(f"  → scaled by {scale:.4f} → new dim: {tuple(round(d, 2) for d in rocket_mesh.dimensions)}")

    # Center on origin, align base to z=0
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    rocket_mesh.location = (0, 0, 0)

    # Most STL rockets are Z-up nose; verify by checking aspect.
    # If Y or X is the longest, rotate to make Z the longest.
    dx, dy, dz = rocket_mesh.dimensions
    if dy > dz and dy > dx:
        # Y is up — rotate to Z
        rocket_mesh.rotation_euler = (math.radians(90), 0, 0)
        bpy.ops.object.transform_apply(rotation=True)
        print("  → rotated Y-up → Z-up")
    elif dx > dz and dx > dy:
        rocket_mesh.rotation_euler = (0, math.radians(90), 0)
        bpy.ops.object.transform_apply(rotation=True)
        print("  → rotated X-up → Z-up")

    # ── Step 5: lift so base touches z=0 (engines below) ──────────
    # Recompute bounding box, find min Z, translate so min Z = -0.5
    # (engines hanging below body)
    min_z = min(v.co.z for v in rocket_mesh.data.vertices)
    rocket_mesh.location.z = -min_z - 0.5
    bpy.ops.object.transform_apply(location=True)
    rocket_mesh.location = (0, 0, 0)
    print(f"  final dimensions: {tuple(round(d, 2) for d in rocket_mesh.dimensions)}")

    # ── Step 6: parent to Rocket EMPTY ────────────────────────────
    rocket_mesh.parent = rocket
    rocket_mesh.matrix_parent_inverse = rocket.matrix_world.inverted()

    # ── Step 7: smooth shading + auto-smooth ──────────────────────
    bpy.ops.object.shade_smooth()
    try:
        # Auto-smooth angle 30° — preserves sharp edges, smooths curved surfaces
        bpy.ops.object.modifier_add(type='NODES')
        # Skip if complex — just enable angle-based smoothing
        rocket_mesh.data.use_auto_smooth = True
        rocket_mesh.data.auto_smooth_angle = math.radians(30)
    except Exception as e:
        print(f"  auto-smooth warn: {e}")

    # ── Step 8: assign XYON_Silver material ───────────────────────
    mat = bpy.data.materials.get(MAT_SILVER)
    if not mat:
        mat = bpy.data.materials.new(MAT_SILVER)
        mat.use_nodes = True
    rocket_mesh.data.materials.clear()
    rocket_mesh.data.materials.append(mat)

    print("[stl] ✓ XYON_Locket_Body imported, scaled, parented, materialized")
    return rocket_mesh

import_stl()
bpy.ops.wm.save_as_mainfile(filepath="/Users/sou/xyon_mars/xyon_mars.blend")
print("[stl] saved blend")
