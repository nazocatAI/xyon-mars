# xyon_materials.py — Marvel PBR material overhaul (Blender 5.1)
# Enhances existing materials in-place — no object reassignment needed
import bpy

def _clr(nt): nt.nodes.clear()
def _nd(nt, t, x=0, y=0):
    n = nt.nodes.new(t); n.location = (x, y); return n
def _lk(nt, a, b): nt.links.new(a, b)

def _cmix(nt, x, y, blend='MIX'):
    """Blender 5.1 ShaderNodeMix RGBA: in[0]=Factor, in[6]=A, in[7]=B, out[2]=Result"""
    n = _nd(nt, 'ShaderNodeMix', x, y)
    n.data_type = 'RGBA'; n.blend_type = blend
    return n

def _get_or_make(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)

# ─── XYON_Silver — main rocket body (brushed anisotropic metal) ──────
def enhance_xyon_silver():
    mat = _get_or_make("XYON_Silver")
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)

    out   = _nd(nt, 'ShaderNodeOutputMaterial', 800, 0)
    bsdf  = _nd(nt, 'ShaderNodeBsdfPrincipled',   0, 0)
    coord = _nd(nt, 'ShaderNodeTexCoord',       -750, 0)

    bsdf.inputs['Base Color'].default_value   = (0.75, 0.75, 0.77, 1)
    bsdf.inputs['Metallic'].default_value     = 1.0
    bsdf.inputs['Roughness'].default_value    = 0.15
    bsdf.inputs['Anisotropic'].default_value  = 0.65
    bsdf.inputs['Anisotropic Rotation'].default_value = 0.0

    # Scratch noise for roughness variation
    n_scratch = _nd(nt, 'ShaderNodeTexNoise', -550, 200)
    n_scratch.inputs['Scale'].default_value     = 130.0
    n_scratch.inputs['Detail'].default_value    = 12.0
    n_scratch.inputs['Roughness'].default_value = 0.68
    n_scratch.inputs['Distortion'].default_value= 0.2

    cr_rough = _nd(nt, 'ShaderNodeValToRGB', -280, 200)
    cr_rough.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1)
    cr_rough.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1)

    # Panel line bump
    n_panel = _nd(nt, 'ShaderNodeTexNoise', -550, -50)
    n_panel.inputs['Scale'].default_value    = 10.0
    n_panel.inputs['Detail'].default_value   = 6.0
    n_panel.inputs['Roughness'].default_value= 0.5

    bump = _nd(nt, 'ShaderNodeBump', -280, -50)
    bump.inputs['Strength'].default_value  = 0.30
    bump.inputs['Distance'].default_value  = 0.003

    _lk(nt, coord.outputs['Object'],       n_scratch.inputs['Vector'])
    _lk(nt, coord.outputs['Object'],       n_panel.inputs['Vector'])
    _lk(nt, n_scratch.outputs['Factor'],   cr_rough.inputs['Factor'])
    _lk(nt, cr_rough.outputs['Color'],     bsdf.inputs['Roughness'])
    _lk(nt, n_panel.outputs['Factor'],     bump.inputs['Height'])
    _lk(nt, bump.outputs['Normal'],        bsdf.inputs['Normal'])
    _lk(nt, bsdf.outputs['BSDF'],          out.inputs['Surface'])
    print("[mat] XYON_Silver → PBR brushed metal")

# ─── XYON_Dark — dark carbon/composite panels ───────────────────────
def enhance_xyon_dark():
    mat = _get_or_make("XYON_Dark")
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)

    out  = _nd(nt, 'ShaderNodeOutputMaterial', 600, 0)
    bsdf = _nd(nt, 'ShaderNodeBsdfPrincipled',   0, 0)
    coord= _nd(nt, 'ShaderNodeTexCoord',        -550, 0)

    bsdf.inputs['Base Color'].default_value   = (0.04, 0.04, 0.05, 1)
    bsdf.inputs['Metallic'].default_value     = 0.4
    bsdf.inputs['Roughness'].default_value    = 0.22
    bsdf.inputs['Specular IOR Level'].default_value = 0.7

    # Carbon fiber weave texture
    n_weave = _nd(nt, 'ShaderNodeTexNoise', -350, 50)
    n_weave.inputs['Scale'].default_value     = 80.0
    n_weave.inputs['Detail'].default_value    = 8.0
    n_weave.inputs['Roughness'].default_value = 0.7

    cr_w = _nd(nt, 'ShaderNodeValToRGB', -150, 50)
    cr_w.color_ramp.elements[0].color = (0.02, 0.02, 0.02, 1)
    cr_w.color_ramp.elements[1].color = (0.12, 0.12, 0.14, 1)
    cr_w.color_ramp.elements[0].position = 0.3
    cr_w.color_ramp.elements[1].position = 0.7

    bump = _nd(nt, 'ShaderNodeBump', -150, -50)
    bump.inputs['Strength'].default_value = 0.2
    bump.inputs['Distance'].default_value = 0.002

    _lk(nt, coord.outputs['Object'],  n_weave.inputs['Vector'])
    _lk(nt, n_weave.outputs['Factor'], cr_w.inputs['Factor'])
    _lk(nt, cr_w.outputs['Color'],    bsdf.inputs['Base Color'])
    _lk(nt, n_weave.outputs['Factor'], bump.inputs['Height'])
    _lk(nt, bump.outputs['Normal'],   bsdf.inputs['Normal'])
    _lk(nt, bsdf.outputs['BSDF'],     out.inputs['Surface'])
    print("[mat] XYON_Dark → carbon composite")

# ─── XYON_Nozzle — Raptor-style bell (heat staining + cooling tubes) ──
# Real rocket bells have:
#   - Throat: copper-orange (700°C+ thermal patina)
#   - Mid: amber→steel gradient (300-700°C)
#   - Exit: dark soot-stained nickel
#   - Vertical cooling tube ridges along the bell wall
#   - Inner surface: hot glow (engine fire reflection)
def enhance_xyon_nozzle():
    mat = _get_or_make("XYON_Nozzle")
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)

    out  = _nd(nt, 'ShaderNodeOutputMaterial', 900, 0)
    mix  = _nd(nt, 'ShaderNodeMixShader',       700, 0)
    bsdf = _nd(nt, 'ShaderNodeBsdfPrincipled',  300, 100)
    emit = _nd(nt, 'ShaderNodeEmission',        300, -250)
    coord= _nd(nt, 'ShaderNodeTexCoord',       -800, 0)
    sep  = _nd(nt, 'ShaderNodeSeparateXYZ',    -600, 100)

    bsdf.inputs['Metallic'].default_value     = 1.0
    bsdf.inputs['Roughness'].default_value    = 0.22   # not mirror — heat-roughened
    try:
        bsdf.inputs['Anisotropic'].default_value = 0.45     # vertical brushing
        bsdf.inputs['Anisotropic Rotation'].default_value = 0.25
    except Exception: pass

    # ── Heat color gradient along Z (vertical axis of bell) ────────
    # Z=0 (throat top) → orange-copper. Z=-length (exit) → dark soot.
    # Bells are typically -0.35 to 0 in z; remap to 0..1
    map_z = _nd(nt, 'ShaderNodeMapRange', -400, 100)
    map_z.inputs['From Min'].default_value = -0.45
    map_z.inputs['From Max'].default_value = 0.0
    map_z.inputs['To Min'].default_value   = 0.0
    map_z.inputs['To Max'].default_value   = 1.0

    cr_heat = _nd(nt, 'ShaderNodeValToRGB', -180, 100)
    e = cr_heat.color_ramp.elements
    e[0].position = 0.0;  e[0].color = (0.04, 0.04, 0.05, 1)   # soot black (exit)
    e.new(0.30);            e[1].color = (0.18, 0.10, 0.06, 1)   # heat-stained dark
    e.new(0.60);            e[2].color = (0.55, 0.30, 0.08, 1)   # amber heat patina
    e.new(0.85);            e[3].color = (0.75, 0.42, 0.18, 1)   # warm copper
    e[4].position = 1.0;  e[4].color = (0.92, 0.58, 0.28, 1)   # bright copper (throat)

    # ── Roughness gradient: rough at exit (soot), smoother at throat ──
    cr_rough = _nd(nt, 'ShaderNodeValToRGB', -180, -80)
    cr_rough.color_ramp.elements[0].position = 0.0
    cr_rough.color_ramp.elements[0].color    = (0.45, 0.45, 0.45, 1)  # rough at exit
    cr_rough.color_ramp.elements[1].position = 1.0
    cr_rough.color_ramp.elements[1].color    = (0.14, 0.14, 0.14, 1)  # smoother at throat

    # ── Cooling tube ridges — 80 vertical ribs around the bell ──────
    # Use atan2(y,x) on object coords, then sine wave for ridges
    n_ribs = _nd(nt, 'ShaderNodeTexNoise', -600, -300)
    n_ribs.inputs['Scale'].default_value     = 180.0
    n_ribs.inputs['Detail'].default_value    = 2.0
    n_ribs.inputs['Roughness'].default_value = 0.3

    # Actually use a Wave texture for proper periodic ribs around the bell
    wave = _nd(nt, 'ShaderNodeTexWave', -600, -450)
    try:
        wave.wave_type = 'RINGS'
    except Exception: pass
    wave.inputs['Scale'].default_value = 60.0
    wave.inputs['Distortion'].default_value = 0.0
    wave.inputs['Detail'].default_value     = 0.0

    # Combine ridges into bump
    bump = _nd(nt, 'ShaderNodeBump', 50, -400)
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.004

    # Soft inner emission (visible reflection of engine fire on the inside)
    cr_rim = _nd(nt, 'ShaderNodeValToRGB', -180, -250)
    cr_rim.color_ramp.elements[0].position = 0.78
    cr_rim.color_ramp.elements[0].color    = (0, 0, 0, 1)
    cr_rim.color_ramp.elements[1].position = 1.0
    cr_rim.color_ramp.elements[1].color    = (1, 1, 1, 1)

    emit.inputs['Color'].default_value    = (1.0, 0.45, 0.12, 1)
    emit.inputs['Strength'].default_value = 5.5

    _lk(nt, coord.outputs['Object'],   sep.inputs[0])
    _lk(nt, sep.outputs['Z'],          map_z.inputs['Value'])
    _lk(nt, map_z.outputs['Result'],   cr_heat.inputs['Factor'])
    _lk(nt, map_z.outputs['Result'],   cr_rough.inputs['Factor'])
    _lk(nt, map_z.outputs['Result'],   cr_rim.inputs['Factor'])
    _lk(nt, cr_heat.outputs['Color'],  bsdf.inputs['Base Color'])
    _lk(nt, cr_rough.outputs['Color'], bsdf.inputs['Roughness'])
    _lk(nt, coord.outputs['Object'],   wave.inputs['Vector'])
    _lk(nt, wave.outputs['Color'],     bump.inputs['Height'])
    _lk(nt, bump.outputs['Normal'],    bsdf.inputs['Normal'])
    _lk(nt, cr_rim.outputs['Color'],   mix.inputs[0])
    _lk(nt, bsdf.outputs['BSDF'],      mix.inputs[1])
    _lk(nt, emit.outputs['Emission'],  mix.inputs[2])
    _lk(nt, mix.outputs['Shader'],     out.inputs['Surface'])
    print("[mat] XYON_Nozzle → Raptor-style: copper throat + soot exit + cooling tubes")

# ─── Earth_S3 — photorealistic Earth (continents + ocean + atmosphere) ─
def enhance_earth():
    mat = _get_or_make("Earth_S3")
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)

    out    = _nd(nt, 'ShaderNodeOutputMaterial', 900, 0)
    add_sh = _nd(nt, 'ShaderNodeAddShader',      700, 0)
    mix_sh = _nd(nt, 'ShaderNodeMixShader',      500, 100)
    bsdf_l = _nd(nt, 'ShaderNodeBsdfPrincipled',  100, 300)
    bsdf_s = _nd(nt, 'ShaderNodeBsdfPrincipled',  100,   0)
    emit   = _nd(nt, 'ShaderNodeEmission',         100, -300)
    coord  = _nd(nt, 'ShaderNodeTexCoord',        -850, 0)

    bsdf_s.inputs['Base Color'].default_value  = (0.02, 0.07, 0.22, 1)
    bsdf_s.inputs['Metallic'].default_value    = 0.0
    bsdf_s.inputs['Roughness'].default_value   = 0.04
    bsdf_l.inputs['Metallic'].default_value    = 0.0
    bsdf_l.inputs['Roughness'].default_value   = 0.85
    emit.inputs['Color'].default_value         = (0.35, 0.65, 1.0, 1)
    emit.inputs['Strength'].default_value      = 4.5   # Interstellar-grade rim glow

    # Continent shape: Voronoi + noise
    vor = _nd(nt, 'ShaderNodeTexVoronoi', -600, 250)
    vor.voronoi_dimensions = '3D'
    try: vor.feature = 'F1'
    except Exception: pass
    vor.inputs['Scale'].default_value = 3.2

    n_l = _nd(nt, 'ShaderNodeTexNoise', -600, 50)
    n_l.inputs['Scale'].default_value    = 5.5
    n_l.inputs['Detail'].default_value   = 8.0
    n_l.inputs['Roughness'].default_value= 0.58

    m_land = _cmix(nt, -360, 150)
    m_land.inputs[0].default_value = 0.5
    _lk(nt, vor.outputs['Distance'], m_land.inputs[6])
    _lk(nt, n_l.outputs['Factor'],   m_land.inputs[7])

    # Color ramp: deep ocean → coast → green → desert → mountain → snow
    cr_l = _nd(nt, 'ShaderNodeValToRGB', -100, 300)
    e = cr_l.color_ramp.elements
    e[0].position = 0.0;  e[0].color = (0.02, 0.06, 0.22, 1)
    e.new(0.44);           e[1].color = (0.03, 0.14, 0.42, 1)
    e.new(0.50);           e[2].color = (0.15, 0.32, 0.10, 1)
    e.new(0.68);           e[3].color = (0.35, 0.28, 0.12, 1)
    e.new(0.82);           e[4].color = (0.50, 0.48, 0.46, 1)
    e[5].position = 1.0;  e[5].color = (0.92, 0.92, 0.94, 1)

    cr_mask = _nd(nt, 'ShaderNodeValToRGB', -100, 100)
    cr_mask.color_ramp.elements[0].position = 0.46
    cr_mask.color_ramp.elements[1].position = 0.54

    # Cloud layer
    n_c = _nd(nt, 'ShaderNodeTexNoise', -600, -150)
    n_c.inputs['Scale'].default_value    = 9.5
    n_c.inputs['Detail'].default_value   = 7.0
    n_c.inputs['Roughness'].default_value= 0.50

    cr_c = _nd(nt, 'ShaderNodeValToRGB', -100, -150)
    cr_c.color_ramp.elements[0].position = 0.52
    cr_c.color_ramp.elements[0].color    = (0, 0, 0, 1)
    cr_c.color_ramp.elements[1].position = 0.72
    cr_c.color_ramp.elements[1].color    = (1, 1, 1, 1)

    m_c = _cmix(nt, 200, 250, 'OVERLAY')
    m_c.inputs[0].default_value = 0.65

    # Atmosphere Fresnel
    fres = _nd(nt, 'ShaderNodeFresnel', -100, -350)
    fres.inputs['IOR'].default_value = 1.06
    cr_atm = _nd(nt, 'ShaderNodeValToRGB', 120, -380)
    cr_atm.color_ramp.elements[0].position = 0.62
    cr_atm.color_ramp.elements[1].position = 0.90

    _lk(nt, coord.outputs['Object'],   vor.inputs['Vector'])
    _lk(nt, coord.outputs['Object'],   n_l.inputs['Vector'])
    _lk(nt, coord.outputs['Object'],   n_c.inputs['Vector'])
    _lk(nt, m_land.outputs[2],         cr_l.inputs['Factor'])
    _lk(nt, m_land.outputs[2],         cr_mask.inputs['Factor'])
    _lk(nt, cr_l.outputs['Color'],     m_c.inputs[6])
    _lk(nt, n_c.outputs['Factor'],     cr_c.inputs['Factor'])
    _lk(nt, cr_c.outputs['Color'],     m_c.inputs[7])
    _lk(nt, m_c.outputs[2],            bsdf_l.inputs['Base Color'])
    _lk(nt, cr_mask.outputs['Color'],  mix_sh.inputs[0])
    _lk(nt, bsdf_s.outputs['BSDF'],    mix_sh.inputs[1])
    _lk(nt, bsdf_l.outputs['BSDF'],    mix_sh.inputs[2])
    _lk(nt, fres.outputs['Factor'],    cr_atm.inputs['Factor'])
    _lk(nt, cr_atm.outputs['Color'],   emit.inputs['Strength'])
    # ── City lights on Earth night side (Apollo earthrise feel) ─────
    # Bright warm pin-pricks where land mask > 0.5, modulated by hi-freq noise.
    # Cycles' physical lighting handles day/night — emission only visible on
    # unlit side where it's dark enough to register.
    n_city = _nd(nt, 'ShaderNodeTexNoise', -600, -480)
    n_city.inputs['Scale'].default_value     = 380.0   # city-cluster density
    n_city.inputs['Detail'].default_value    = 8.0
    n_city.inputs['Roughness'].default_value = 0.85
    n_city.inputs['Distortion'].default_value= 0.15

    cr_city = _nd(nt, 'ShaderNodeValToRGB', -200, -480)
    cr_city.color_ramp.elements[0].position = 0.72
    cr_city.color_ramp.elements[0].color    = (0, 0, 0, 1)
    cr_city.color_ramp.elements[1].position = 0.84
    cr_city.color_ramp.elements[1].color    = (1.0, 0.78, 0.42, 1)  # sodium-vapor warm

    m_city = _nd(nt, 'ShaderNodeMath', 0, -480)
    m_city.operation = 'MULTIPLY'
    # Multiply land mask (cr_mask color avg) by city ramp factor
    sep_cm = _nd(nt, 'ShaderNodeSeparateColor', -200, -380)
    sep_cc = _nd(nt, 'ShaderNodeSeparateColor', -50,  -480)

    em_city = _nd(nt, 'ShaderNodeEmission', 200, -500)
    em_city.inputs['Color'].default_value    = (1.0, 0.74, 0.38, 1)
    em_city.inputs['Strength'].default_value = 3.5     # dim — only visible on night side

    _lk(nt, coord.outputs['Object'],  n_city.inputs['Vector'])
    _lk(nt, n_city.outputs['Factor'], cr_city.inputs['Factor'])
    _lk(nt, cr_mask.outputs['Color'], sep_cm.inputs['Color'])
    _lk(nt, cr_city.outputs['Color'], sep_cc.inputs['Color'])
    _lk(nt, sep_cm.outputs['Red'],    m_city.inputs[0])  # land mask R
    _lk(nt, sep_cc.outputs['Red'],    m_city.inputs[1])  # city mask R
    _lk(nt, m_city.outputs[0],        em_city.inputs['Strength'])

    add_sh2 = _nd(nt, 'ShaderNodeAddShader', 750, -200)

    _lk(nt, mix_sh.outputs['Shader'],  add_sh.inputs[0])
    _lk(nt, emit.outputs['Emission'],  add_sh.inputs[1])
    _lk(nt, add_sh.outputs['Shader'],  add_sh2.inputs[0])
    _lk(nt, em_city.outputs['Emission'], add_sh2.inputs[1])
    _lk(nt, add_sh2.outputs['Shader'], out.inputs['Surface'])
    print("[mat] Earth_S3 → procedural Earth + atmosphere + city lights")

# ─── Mars_S3 — iron oxide terrain + thin orange haze ─────────────────
def enhance_mars():
    mat = _get_or_make("Mars_S3")
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)

    out    = _nd(nt, 'ShaderNodeOutputMaterial', 700, 0)
    add_sh = _nd(nt, 'ShaderNodeAddShader',      500, 0)
    bsdf   = _nd(nt, 'ShaderNodeBsdfPrincipled',  100, 150)
    emit   = _nd(nt, 'ShaderNodeEmission',         100, -200)
    coord  = _nd(nt, 'ShaderNodeTexCoord',        -700, 0)

    bsdf.inputs['Metallic'].default_value  = 0.0
    bsdf.inputs['Roughness'].default_value = 0.90
    emit.inputs['Color'].default_value     = (0.95, 0.45, 0.16, 1)
    emit.inputs['Strength'].default_value  = 2.8   # warm orange rim, Interstellar feel

    n1 = _nd(nt, 'ShaderNodeTexNoise', -500, 200)
    n1.inputs['Scale'].default_value     = 3.8
    n1.inputs['Detail'].default_value    = 10.0
    n1.inputs['Roughness'].default_value = 0.72
    n1.inputs['Distortion'].default_value= 0.28

    n2 = _nd(nt, 'ShaderNodeTexNoise', -500, 0)
    n2.inputs['Scale'].default_value    = 22.0
    n2.inputs['Detail'].default_value   = 6.0
    n2.inputs['Roughness'].default_value= 0.55

    m_t = _cmix(nt, -260, 100)
    m_t.inputs[0].default_value = 0.42
    _lk(nt, n1.outputs['Factor'], m_t.inputs[6])
    _lk(nt, n2.outputs['Factor'], m_t.inputs[7])

    cr = _nd(nt, 'ShaderNodeValToRGB', 0, 150)
    e = cr.color_ramp.elements
    e[0].position = 0.0;  e[0].color = (0.25, 0.07, 0.03, 1)
    e.new(0.30);           e[1].color = (0.52, 0.16, 0.05, 1)
    e.new(0.58);           e[2].color = (0.70, 0.30, 0.10, 1)
    e.new(0.80);           e[3].color = (0.78, 0.50, 0.24, 1)
    e[4].position = 1.0;  e[4].color = (0.86, 0.74, 0.60, 1)

    bump = _nd(nt, 'ShaderNodeBump', 0, -10)
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.010

    fres = _nd(nt, 'ShaderNodeFresnel', 0, -200)
    fres.inputs['IOR'].default_value = 1.03
    cr_atm = _nd(nt, 'ShaderNodeValToRGB', 200, -220)
    cr_atm.color_ramp.elements[0].position = 0.68
    cr_atm.color_ramp.elements[1].position = 0.92

    _lk(nt, coord.outputs['Object'],  n1.inputs['Vector'])
    _lk(nt, coord.outputs['Object'],  n2.inputs['Vector'])
    _lk(nt, m_t.outputs[2],           cr.inputs['Factor'])
    _lk(nt, m_t.outputs[2],           bump.inputs['Height'])
    _lk(nt, cr.outputs['Color'],      bsdf.inputs['Base Color'])
    _lk(nt, bump.outputs['Normal'],   bsdf.inputs['Normal'])
    _lk(nt, fres.outputs['Factor'],   cr_atm.inputs['Factor'])
    _lk(nt, cr_atm.outputs['Color'],  emit.inputs['Strength'])
    _lk(nt, bsdf.outputs['BSDF'],     add_sh.inputs[0])
    _lk(nt, emit.outputs['Emission'], add_sh.inputs[1])
    _lk(nt, add_sh.outputs['Shader'], out.inputs['Surface'])
    print("[mat] Mars_S3 → iron oxide terrain + atmosphere")

# ─── FLAME / PLUME — bright Cycles-compatible emission ───────────────
def enhance_flame_core():
    mat = bpy.data.materials.get("Core")
    if mat is None: return
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)
    out  = _nd(nt, 'ShaderNodeOutputMaterial', 400, 0)
    emit = _nd(nt, 'ShaderNodeEmission', 0, 0)
    emit.inputs['Color'].default_value    = (1.0, 0.75, 0.25, 1)  # hot white-orange core
    emit.inputs['Strength'].default_value = 35.0                    # GI without washout — GI-lights rocket
    _lk(nt, emit.outputs['Emission'], out.inputs['Surface'])
    print("[mat] Core → bright flame emission (Cycles GI)")

def enhance_flame_outer():
    mat = bpy.data.materials.get("Outer")
    if mat is None: return
    mat.use_nodes = True
    nt = mat.node_tree; _clr(nt)
    out  = _nd(nt, 'ShaderNodeOutputMaterial', 400, 0)
    emit = _nd(nt, 'ShaderNodeEmission', 0, 0)
    emit.inputs['Color'].default_value    = (1.0, 0.35, 0.05, 1)  # orange exhaust
    emit.inputs['Strength'].default_value = 12.0
    _lk(nt, emit.outputs['Emission'], out.inputs['Surface'])
    print("[mat] Outer → orange exhaust emission (Cycles GI)")

# ─── Diamond — keep glassy ────────────────────────────────────────────
def enhance_diamond():
    mat = bpy.data.materials.get("Diamond")
    if mat is None: return
    if not mat.use_nodes: return
    # Already glass-like from .blend; just ensure transmission
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        try:
            bsdf.inputs['Transmission Weight'].default_value = 1.0
            bsdf.inputs['IOR'].default_value = 2.42
        except Exception: pass
    print("[mat] Diamond → glass transmission")

# ─── MAIN ─────────────────────────────────────────────────────────────
try:
    enhance_xyon_silver()
    enhance_xyon_dark()
    enhance_xyon_nozzle()
    enhance_earth()
    enhance_mars()
    enhance_flame_core()
    enhance_flame_outer()
    enhance_diamond()
    print("[xyon_materials] ✓ All materials upgraded (Blender 5.1)")
except Exception as ex:
    import traceback
    print(f"[xyon_materials] ERROR: {ex}")
    traceback.print_exc()
