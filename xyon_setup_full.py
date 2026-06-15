# xyon_setup_full.py — combined rocket setup:
#   1. Rebuild XLM_* launch-phase procedural rocket (for frames 1-1440)
#   2. Rebuild RE-1 engine bells
#   3. Rename imported STL to "AssembledShip" (for frames 1440+, post-docking)
#   4. Save blend
import bpy, math, bmesh, os

# ────────────────────────────────────────────────────────────────────
# A. RE-BUILD LAUNCH-PHASE PROCEDURAL ROCKET (XLM_*)
# ────────────────────────────────────────────────────────────────────
R_RAD   = 0.45
R_RING  = 0.50
R_NOSE  = 0.45
R_SKIRT = 0.50

MAT_SILVER = "XYON_Silver"
MAT_DARK   = "XYON_Dark"
MAT_NOZZLE = "XYON_Nozzle"

def _ensure_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m

def _assign(obj, matname):
    m = _ensure_mat(matname)
    obj.data.materials.clear()
    obj.data.materials.append(m)

def _del_by_prefix(parent_name, prefixes):
    p = bpy.data.objects.get(parent_name)
    if not p: return
    for c in list(p.children):
        if any(c.name.startswith(pre) for pre in prefixes):
            bpy.data.objects.remove(c, do_unlink=True)

def _cyl(name, parent, z, r, h, mat, segs=64, taper_top=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if taper_top is None:
        bmesh.ops.create_cone(bm, segments=segs, radius1=r, radius2=r,
                              depth=h, cap_ends=True, cap_tris=False)
    else:
        bmesh.ops.create_cone(bm, segments=segs, radius1=r, radius2=taper_top,
                              depth=h, cap_ends=True, cap_tris=False)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (0, 0, z); obj.parent = parent
    _assign(obj, mat)
    for p in mesh.polygons: p.use_smooth = True
    return obj

def _cone(name, parent, z, r_base, h, mat, segs=64):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=segs, radius1=r_base, radius2=0.0,
                          depth=h, cap_ends=True, cap_tris=False)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (0, 0, z); obj.parent = parent
    _assign(obj, mat)
    for p in mesh.polygons: p.use_smooth = True
    return obj

def _box(name, parent, loc, sz, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,0))
    obj = bpy.context.object
    obj.name = name; obj.scale = sz; obj.location = loc; obj.parent = parent
    _assign(obj, mat)
    return obj

def _leg(name, parent_empty, angle_deg):
    rad = math.radians(angle_deg)
    pivot_r = R_RAD * 0.95
    px = pivot_r * math.cos(rad); py = pivot_r * math.sin(rad); pz = 0.6
    hinge = bpy.data.objects.new(name + "_hinge", None)
    hinge.empty_display_type = 'PLAIN_AXES'; hinge.empty_display_size = 0.1
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = (px, py, pz); hinge.rotation_euler = (0, 0, rad)
    hinge.parent = parent_empty
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.6, 0, -0.05))
    strut = bpy.context.object
    strut.name = name + "_strut"; strut.scale = (1.2, 0.07, 0.07); strut.parent = hinge
    _assign(strut, MAT_DARK)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.04, location=(1.2, 0, -0.05))
    foot = bpy.context.object
    foot.name = name + "_foot"; foot.parent = hinge
    _assign(foot, MAT_DARK)
    hinge.rotation_euler = (0, math.radians(-78), rad)
    return hinge

def _bell(name, parent, loc, throat_r, exit_r, length, segs=48, mat=MAT_NOZZLE):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    N = 18
    rings = []
    for i in range(N + 1):
        t = i / N
        r = throat_r + (exit_r - throat_r) * (t ** 0.62)
        z = -length * t
        ring = []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j+1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((a[k], a[kn], b[kn], b[k]))
    bm.faces.new(rings[0])
    bm.normal_update()
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc; obj.parent = parent
    obj.data.materials.append(_ensure_mat(mat))
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def build_launch_rocket():
    rocket = bpy.data.objects.get("Rocket")
    if not rocket:
        print("[setup] no Rocket EMPTY"); return

    print("[setup] purging old launch geometry...")
    _del_by_prefix("Rocket", ("XLM_", "Rocket_Eng", "円柱", "Leg_"))
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

    # Launch-phase XYON-Locket Mark1 body
    _cyl("XLM_S1_skirt", rocket, z=0.9,   r=R_RAD,   h=0.6,  mat=MAT_DARK, taper_top=R_RAD)
    _cyl("XLM_S1_flare", rocket, z=0.3,   r=R_SKIRT, h=0.6,  mat=MAT_DARK, taper_top=R_RAD)
    _cyl("XLM_S1_tank",  rocket, z=2.9,   r=R_RAD,   h=3.4,  mat=MAT_SILVER)
    _cyl("XLM_S1_band",  rocket, z=4.65,  r=R_RAD*1.02, h=0.10, mat=MAT_DARK)
    _cyl("XLM_dock_lo",  rocket, z=4.90,  r=R_RING,  h=0.20, mat=MAT_DARK)
    _cyl("XLM_S2_tank",  rocket, z=6.55,  r=R_RAD,   h=3.10, mat=MAT_SILVER)
    _cyl("XLM_S2_band",  rocket, z=8.15,  r=R_RAD*1.02, h=0.10, mat=MAT_DARK)
    _cyl("XLM_dock_hi",  rocket, z=8.35,  r=R_RING,  h=0.20, mat=MAT_DARK)
    _cyl("XLM_pay_mod",  rocket, z=8.95,  r=R_RAD,   h=1.10, mat=MAT_SILVER, taper_top=R_RAD*0.95)
    _cyl("XLM_fair_cyl", rocket, z=10.20, r=R_RAD*0.95, h=1.20, mat=MAT_SILVER)
    _cone("XLM_nose",    rocket, z=11.30, r_base=R_RAD*0.95, h=1.10, mat=MAT_SILVER)
    _box("XLM_mark1",    rocket, loc=(R_RAD*1.01, 0, 2.0),  sz=(0.005, 0.30, 0.18), mat=MAT_DARK)
    _box("XLM_logostripe", rocket, loc=(R_RAD*1.01, 0, 6.0), sz=(0.003, 0.10, 2.5), mat=MAT_DARK)

    # Engines (RE-1 bells × 6)
    ring_r = 0.22
    for i in range(6):
        ang = 2 * math.pi * i / 6
        cx = ring_r * math.cos(ang); cy = ring_r * math.sin(ang)
        ch = _cyl(f"Rocket_Eng{i}_cc", rocket, z=-0.15, r=0.08, h=0.18, mat=MAT_DARK)
        ch.location = (cx, cy, -0.15)
        _bell(f"Rocket_Eng{i}_bell", rocket, (cx, cy, -0.35),
              throat_r=0.06, exit_r=0.14, length=0.42, mat=MAT_NOZZLE)

    # Landing legs
    for i, az in enumerate((0, 90, 180, 270)):
        _leg(f"Leg_{i}", rocket, az)

    # Module siblings (ModA/B/C)
    for nm, has_engines in (("ModA",True),("ModB",False),("ModC",True)):
        p = bpy.data.objects.get(nm)
        if not p: continue
        for c in list(p.children):
            if c.name.startswith("XLM_") or c.name.startswith("ModA_Eng"):
                bpy.data.objects.remove(c, do_unlink=True)
        _cyl(f"XLM_{nm}_tank", p, z=0.0, r=R_RAD, h=4.5, mat=MAT_SILVER)
        _cyl(f"XLM_{nm}_dock_top", p, z=2.30,  r=R_RING, h=0.20, mat=MAT_DARK)
        _cyl(f"XLM_{nm}_dock_bot", p, z=-2.30, r=R_RING, h=0.20, mat=MAT_DARK)
        _cyl(f"XLM_{nm}_band",     p, z=0.0,   r=R_RAD*1.02, h=0.08, mat=MAT_DARK)

    print("[setup] ✓ launch-phase XLM_* rocket rebuilt")

# ────────────────────────────────────────────────────────────────────
# B. RENAME STL TO "AssembledShip"
# ────────────────────────────────────────────────────────────────────
def setup_assembled_ship():
    # The STL was imported earlier as "XYON_Locket_Body"
    ship = bpy.data.objects.get("XYON_Locket_Body")
    if ship is None:
        # Maybe blender renamed it; try to find one parented to Rocket
        rocket = bpy.data.objects.get("Rocket")
        if rocket:
            for c in rocket.children:
                if c.type == 'MESH' and len(c.data.vertices) > 1000:
                    ship = c; break
    if ship is None:
        print("[setup] AssembledShip: no STL mesh found, skipping"); return

    ship.name = "AssembledShip"
    # Default: hidden (only shown after p>=0.40)
    ship.hide_render = True
    ship.hide_viewport = True
    print(f"[setup] ✓ STL renamed to AssembledShip (hidden by default)")

build_launch_rocket()
setup_assembled_ship()
bpy.ops.wm.save_as_mainfile(filepath="/Users/sou/xyon_mars/xyon_mars.blend")
print("[setup] saved blend")
