# xyon_engines.py — replace ornate "Fusion" engines with realistic bell nozzles
# RE-1 spec: methane/LOX, 6 sea-level engines for Stage 1, 1 vacuum engine for Stage 2.
# Sea-level bell: short, wide throat → small exit (1:8 expansion).
# Vacuum bell: long, slim throat → large exit (1:80+ expansion, Merlin Vacuum style).
import bpy, math, bmesh

MAT_NOZZLE = "XYON_Nozzle"
MAT_DARK   = "XYON_Dark"

def _ensure_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m

def _bell(name, parent, loc, throat_r, exit_r, length, segs=48, mat=MAT_NOZZLE):
    """Create a parabolic-arc bell nozzle.
    Top opening is the throat (small), bottom opening is the exit (large).
    Curve shape: bell follows a 70%-arc parabola (real rocket nozzle profile).
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # Build profile vertices along z, then rotate-extrude
    N_SLICES = 18
    profile = []
    for i in range(N_SLICES + 1):
        t = i / N_SLICES
        # Parabolic bell — radius interpolates exponentially from throat→exit
        # Real bell profile is a truncated parabola section
        # Use: r(t) = throat + (exit - throat) * t^0.62
        r = throat_r + (exit_r - throat_r) * (t ** 0.62)
        z = -length * t   # bell extends downward from throat
        profile.append((r, z))

    # Build mesh: rotate profile around z axis
    rings = []
    for (r, z) in profile:
        ring = []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z))
            ring.append(v)
        rings.append(ring)

    # Faces between rings
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j+1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((a[k], a[kn], b[kn], b[k]))

    # Cap top (throat) — closed ring
    bm.faces.new(rings[0])

    bm.normal_update()
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.parent = parent
    obj.data.materials.append(_ensure_mat(mat))
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def _combustion_chamber(name, parent, loc, r, h, mat=MAT_DARK):
    """Combustion chamber above the bell — small dark cylinder."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=32, radius1=r, radius2=r,
                          depth=h, cap_ends=True, cap_tris=False)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.parent = parent
    obj.data.materials.append(_ensure_mat(mat))
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def _del_engine_meshes(parent_name, prefix):
    p = bpy.data.objects.get(parent_name)
    if not p: return
    to_del = [c for c in list(p.children) if c.name.startswith(prefix)]
    for c in to_del:
        bpy.data.objects.remove(c, do_unlink=True)

def build_realistic_engines():
    # Stage 1: 6 sea-level engines clustered hexagonally
    rocket = bpy.data.objects.get("Rocket")
    if not rocket:
        print("[engines] no Rocket EMPTY"); return

    print("[engines] removing old ornate engines...")
    _del_engine_meshes("Rocket", "Rocket_Eng")
    _del_engine_meshes("ModA",   "ModA_Eng")

    # Engine cluster geometry: 6 around z, centered at ring of radius 0.22
    # Each engine: combustion chamber + bell
    ring_r = 0.22
    z_chamber = -0.15      # combustion chamber center
    z_bell    = -0.35      # bell top (throat)

    # Sea-level bell: throat 0.06, exit 0.12, length 0.32 (compact, 4:1 expansion)
    for i in range(6):
        ang = 2 * math.pi * i / 6
        cx = ring_r * math.cos(ang)
        cy = ring_r * math.sin(ang)
        _combustion_chamber(f"Rocket_Eng{i}_cc", rocket,
                            (cx, cy, z_chamber), r=0.08, h=0.18, mat=MAT_DARK)
        _bell(f"Rocket_Eng{i}_bell", rocket,
              (cx, cy, z_bell),
              throat_r=0.06, exit_r=0.14, length=0.42, mat=MAT_NOZZLE)

    # Center "ModA Eng" — Mars Lander module also has 6 small engines
    moda = bpy.data.objects.get("ModA")
    if moda:
        for i in range(6):
            ang = 2 * math.pi * i / 6
            cx = ring_r * 0.7 * math.cos(ang)
            cy = ring_r * 0.7 * math.sin(ang)
            _combustion_chamber(f"ModA_Eng{i}_cc", moda,
                                (cx, cy, -2.65), r=0.06, h=0.12, mat=MAT_DARK)
            _bell(f"ModA_Eng{i}_bell", moda,
                  (cx, cy, -2.80),
                  throat_r=0.045, exit_r=0.10, length=0.30, mat=MAT_NOZZLE)

    # Hide the old "FusionEngine_src" reference mesh (don't delete in case used)
    fes = bpy.data.objects.get("FusionEngine_src")
    if fes:
        fes.hide_render = True
        fes.hide_viewport = True

    print("[engines] ✓ 6 sea-level RE-1 bells on Stage 1 + 6 small RE-1 on ModA")

build_realistic_engines()
