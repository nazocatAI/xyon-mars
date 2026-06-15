# xyon_rocket.py — XYON-Locket Mark1 geometry rebuild (Blender 5.1)
# Replaces old 円柱*** cylinders under Rocket/ModA/ModB/ModC with proper
# spec-sheet geometry. Preserves animation parent EMPTYs.
import bpy, math, bmesh

# Scene units: 1 unit ≈ ~10m (rocket 12 units tall = ~122m to spec)
# Diameter: 0.9 units = ~9m (matches spec)
R_RAD  = 0.45      # body radius
R_RING = 0.50      # docking ring radius (slight bulge)
R_NOSE = 0.45      # payload fairing base radius
R_SKIRT = 0.50     # engine skirt flare radius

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

def _del_children_named(parent_name, name_prefix):
    p = bpy.data.objects.get(parent_name)
    if not p: return
    to_del = [c for c in list(p.children) if c.name.startswith(name_prefix)]
    for c in to_del:
        bpy.data.objects.remove(c, do_unlink=True)
    # Also clear leftover orphan meshes
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

def _cyl(name, parent, z, r, h, mat, segs=64, taper_top=None):
    """Create a cylinder (or truncated cone if taper_top given)."""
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
    obj.location = (0, 0, z)
    obj.parent = parent
    _assign(obj, mat)
    # Smooth shading on curved surfaces
    for p in mesh.polygons: p.use_smooth = True
    return obj

def _cone(name, parent, z, r_base, h, mat, segs=64):
    """Pointed cone for nose fairing."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=segs, radius1=r_base, radius2=0.0,
                          depth=h, cap_ends=True, cap_tris=False)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (0, 0, z)
    obj.parent = parent
    _assign(obj, mat)
    for p in mesh.polygons: p.use_smooth = True
    return obj

def _box(name, parent, loc, sz, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,0))
    obj = bpy.context.object
    obj.name = name
    obj.scale = sz
    obj.location = loc
    obj.rotation_euler = rot
    obj.parent = parent
    _assign(obj, mat)
    return obj

def _leg(name, parent_empty, angle_deg):
    """A landing leg: a hinge EMPTY + a strut box.
    The hinge EMPTY rotates around its local Y to fold/deploy.
    parent_empty: parent (Rocket)
    angle_deg: azimuth around rocket (0/90/180/270)
    """
    rad = math.radians(angle_deg)
    pivot_r = R_RAD * 0.95     # attachment on rocket body
    px = pivot_r * math.cos(rad)
    py = pivot_r * math.sin(rad)
    pz = 0.6                   # pivot height (above engine skirt)

    hinge = bpy.data.objects.new(name + "_hinge", None)
    hinge.empty_display_type = 'PLAIN_AXES'
    hinge.empty_display_size = 0.1
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = (px, py, pz)
    hinge.rotation_euler = (0, 0, rad)   # orient strut outward
    hinge.parent = parent_empty

    # Strut: along the hinge's local X axis (so rotating around Y folds it)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.6, 0, -0.05))
    strut = bpy.context.object
    strut.name = name + "_strut"
    strut.scale = (1.2, 0.07, 0.07)   # length 1.2, thin
    strut.parent = hinge
    _assign(strut, MAT_DARK)

    # Foot pad
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.04, location=(1.2, 0, -0.05))
    foot = bpy.context.object
    foot.name = name + "_foot"
    foot.parent = hinge
    _assign(foot, MAT_DARK)
    for p in foot.data.polygons: p.use_smooth = True

    # Default: folded against body (rotated up ~80°)
    hinge.rotation_euler = (0, math.radians(-78), rad)
    return hinge

def build_xyon_locket():
    rocket = bpy.data.objects.get("Rocket")
    if not rocket:
        print("[rocket] ERROR: no Rocket EMPTY found"); return

    print("[rocket] purging old 円柱 children of Rocket/ModA/ModB/ModC...")
    for pn in ("Rocket","ModA","ModB","ModC"):
        _del_children_named(pn, "円柱")
        _del_children_named(pn, "XLM")  # for re-runs of this script

    # Also remove old landing leg hinges if any
    for o in list(bpy.data.objects):
        if o.name.startswith("Leg_"):
            bpy.data.objects.remove(o, do_unlink=True)

    # ── Rocket build, z-up, from bottom to top ──────────────────────
    # Total: ~12 units tall (matches existing animation scale)
    #
    #  z=11.0–12.0 : nose cone (1.0 tall)
    #  z= 9.6–11.0 : fairing cyl (1.4 tall)
    #  z= 9.4– 9.6 : upper docking ring (0.2)
    #  z= 8.3– 9.4 : payload/landing module (1.1)
    #  z= 8.1– 8.3 : transition ring (0.2)
    #  z= 5.0– 8.1 : Stage 2 tank (3.1)
    #  z= 4.8– 5.0 : lower docking ring (0.2)
    #  z= 4.6– 4.8 : stage 1 top cap (0.2)
    #  z= 1.2– 4.6 : Stage 1 tank (3.4)
    #  z= 0.6– 1.2 : engine skirt with flare (0.6)
    #  z= 0.0– 0.6 : engine mount section
    #
    # Each segment is its own object so panel lines emerge naturally

    # Engine skirt (slight flare outward)
    _cyl("XLM_S1_skirt", rocket, z=0.9, r=R_RAD, h=0.6, mat=MAT_DARK, taper_top=R_RAD)
    _cyl("XLM_S1_flare", rocket, z=0.3, r=R_SKIRT, h=0.6, mat=MAT_DARK, taper_top=R_RAD)

    # Stage 1 tank — primary white body, with subtle dark band at top
    _cyl("XLM_S1_tank",  rocket, z=2.9, r=R_RAD, h=3.4, mat=MAT_SILVER)
    _cyl("XLM_S1_band",  rocket, z=4.65, r=R_RAD*1.02, h=0.10, mat=MAT_DARK)

    # Lower docking ring (bulge — matches "ドッキングポート（下部）")
    _cyl("XLM_dock_lo",  rocket, z=4.90, r=R_RING, h=0.20, mat=MAT_DARK)

    # Stage 2 tank
    _cyl("XLM_S2_tank",  rocket, z=6.55, r=R_RAD, h=3.10, mat=MAT_SILVER)
    _cyl("XLM_S2_band",  rocket, z=8.15, r=R_RAD*1.02, h=0.10, mat=MAT_DARK)

    # Upper docking ring
    _cyl("XLM_dock_hi",  rocket, z=8.35, r=R_RING, h=0.20, mat=MAT_DARK)

    # Payload / landing module (slightly tapered up)
    _cyl("XLM_pay_mod",  rocket, z=8.95, r=R_RAD, h=1.10, mat=MAT_SILVER,
         taper_top=R_RAD*0.95)

    # Fairing cylinder
    _cyl("XLM_fair_cyl", rocket, z=10.20, r=R_RAD*0.95, h=1.20, mat=MAT_SILVER)

    # Nose cone — ogive-ish, tip at z=11.85
    _cone("XLM_nose",    rocket, z=11.30, r_base=R_RAD*0.95, h=1.10, mat=MAT_SILVER)

    # Mark1 badge plate (small dark rectangle on lower stage)
    _box("XLM_mark1", rocket, loc=(R_RAD*1.01, 0, 2.0), sz=(0.005, 0.30, 0.18),
         mat=MAT_DARK)

    # XYON text strip (vertical dark stripe on body — placeholder for decal)
    _box("XLM_logostripe", rocket, loc=(R_RAD*1.01, 0, 6.0), sz=(0.003, 0.10, 2.5),
         mat=MAT_DARK)

    # ── Landing legs ×4 (folded by default; deployed in anim) ──────
    for i, az in enumerate((0, 90, 180, 270)):
        _leg(f"Leg_{i}", rocket, az)

    # ── ModA/B/C: similar but shorter (single-stage docking modules) ──
    for nm, has_engines in (("ModA",True),("ModB",False),("ModC",True)):
        p = bpy.data.objects.get(nm)
        if not p: continue
        # body (taller than original)
        _cyl(f"XLM_{nm}_tank", p, z=0.0, r=R_RAD, h=4.5, mat=MAT_SILVER)
        # docking rings at both ends
        _cyl(f"XLM_{nm}_dock_top", p, z=2.30, r=R_RING, h=0.20, mat=MAT_DARK)
        _cyl(f"XLM_{nm}_dock_bot", p, z=-2.30, r=R_RING, h=0.20, mat=MAT_DARK)
        # subtle middle band
        _cyl(f"XLM_{nm}_band", p, z=0.0, r=R_RAD*1.02, h=0.08, mat=MAT_DARK)
        if not has_engines:
            # ModB is a tank-only segment — add a "fuel" stripe
            _box(f"XLM_{nm}_stripe", p, loc=(R_RAD*1.01, 0, 0.0),
                 sz=(0.004, 0.06, 1.5), mat=MAT_DARK)

    print("[rocket] ✓ XYON-Locket Mark1 geometry built")
    print("  - 9 body sections + nose cone + 2 docking rings + Mark1 badge")
    print("  - 4 landing legs (folded; deploys in xyon_anim at Mars arrival)")

build_xyon_locket()
