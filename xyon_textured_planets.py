# xyon_textured_planets.py — replace procedural Earth/Mars with real NASA textures.
# Photoreal upgrade: 8K Blue Marble + cloud layer + night lights + ocean spec map.
import bpy, math, os

TEX_DIR = "/Volumes/2/xyon_mars/textures"
EARTH_DAY    = f"{TEX_DIR}/earth/earth_day_8k.tif"
EARTH_CLOUDS = f"{TEX_DIR}/earth/earth_clouds_8k.tif"
EARTH_NIGHT  = f"{TEX_DIR}/earth/earth_lights_8k.jpg"
EARTH_SPEC   = f"{TEX_DIR}/earth/earth_specular.jpg"
MARS_COLOR   = f"{TEX_DIR}/mars/mars_8k.jpg"
SPACE_HDRI   = f"{TEX_DIR}/space/satara_night_4k.hdr"

def _img(path):
    """Load image, returns None if file missing."""
    if not os.path.isfile(path):
        print(f"  ⚠ missing: {path}"); return None
    # avoid re-loading
    name = os.path.basename(path)
    for img in bpy.data.images:
        if img.filepath == path or img.name == name:
            return img
    return bpy.data.images.load(path)

def textured_earth():
    """Photoreal Earth: NASA Blue Marble day + clouds + night lights + sun-side spec."""
    mat = bpy.data.materials.get("Earth_S3") or bpy.data.materials.new("Earth_S3")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)

    out  = nt.nodes.new('ShaderNodeOutputMaterial');     out.location  = (1400, 0)
    addS = nt.nodes.new('ShaderNodeAddShader');          addS.location = (1180, 0)
    mixD = nt.nodes.new('ShaderNodeMixShader');          mixD.location = (950, 100)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled');     bsdf.location = (700, 200)
    nightE = nt.nodes.new('ShaderNodeEmission');         nightE.location=(700, -200)
    atmE = nt.nodes.new('ShaderNodeEmission');           atmE.location = (700, -500)
    coord= nt.nodes.new('ShaderNodeTexCoord');           coord.location= (-1100, 0)
    mapn = nt.nodes.new('ShaderNodeMapping');            mapn.location = (-900, 0)

    # ── Day texture (NASA Blue Marble) ──
    day = nt.nodes.new('ShaderNodeTexImage'); day.location = (-700, 400)
    img_day = _img(EARTH_DAY)
    if img_day: day.image = img_day

    # ── Cloud layer (NASA cloud composite) ──
    cld = nt.nodes.new('ShaderNodeTexImage'); cld.location = (-700, 150)
    img_cld = _img(EARTH_CLOUDS)
    if img_cld:
        cld.image = img_cld
        try: cld.image.colorspace_settings.name = 'Non-Color'
        except: pass

    # ── Night lights (cities) ──
    night = nt.nodes.new('ShaderNodeTexImage'); night.location = (-700, -100)
    img_night = _img(EARTH_NIGHT)
    if img_night: night.image = img_night

    # ── Specular map (ocean shine) ──
    spec = nt.nodes.new('ShaderNodeTexImage'); spec.location = (-700, -350)
    img_spec = _img(EARTH_SPEC)
    if img_spec:
        spec.image = img_spec
        try: spec.image.colorspace_settings.name = 'Non-Color'
        except: pass

    # ── Combine clouds over day ──
    mixCl = nt.nodes.new('ShaderNodeMix'); mixCl.location = (-200, 300)
    mixCl.data_type = 'RGBA'; mixCl.blend_type = 'OVERLAY'
    mixCl.inputs[0].default_value = 0.85   # cloud opacity

    # ── Day side mask (Fresnel-like): brighter where sun hits ──
    # Use Layer Weight to detect day side via Facing
    lwy = nt.nodes.new('ShaderNodeLayerWeight'); lwy.location = (-400, -200)
    lwy.inputs['Blend'].default_value = 0.4

    # Day-side mask for night lights: only show on dark side
    inv = nt.nodes.new('ShaderNodeMath'); inv.location = (-200, -200)
    inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0

    # ── Atmosphere Fresnel rim glow (blue) ──
    fres = nt.nodes.new('ShaderNodeFresnel'); fres.location = (200, -500)
    fres.inputs['IOR'].default_value = 1.07
    crAtm = nt.nodes.new('ShaderNodeValToRGB'); crAtm.location = (380, -500)
    crAtm.color_ramp.elements[0].position = 0.55
    crAtm.color_ramp.elements[0].color    = (0, 0, 0, 1)
    crAtm.color_ramp.elements[1].position = 0.92
    crAtm.color_ramp.elements[1].color    = (1, 1, 1, 1)

    # ── BSDF setup ──
    bsdf.inputs['Roughness'].default_value = 0.78
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.5
    except: pass
    bsdf.inputs['Metallic'].default_value  = 0.0

    # ── Atmosphere emission ──
    atmE.inputs['Color'].default_value    = (0.35, 0.65, 1.0, 1)
    atmE.inputs['Strength'].default_value = 5.0

    # ── Night light emission ──
    nightE.inputs['Strength'].default_value = 6.0

    # ── Links ──
    nt.links.new(coord.outputs['UV'],     mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'],  day.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'],  cld.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'],  night.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'],  spec.inputs['Vector'])
    nt.links.new(day.outputs['Color'],    mixCl.inputs[6])
    nt.links.new(cld.outputs['Color'],    mixCl.inputs[7])
    nt.links.new(cld.outputs['Color'],    mixCl.inputs[0])
    nt.links.new(mixCl.outputs[2],        bsdf.inputs['Base Color'])
    nt.links.new(spec.outputs['Color'],   bsdf.inputs['Roughness'])
    nt.links.new(night.outputs['Color'],  nightE.inputs['Color'])
    # Use layer weight Facing to mask night side (dark side gets night lights)
    nt.links.new(lwy.outputs['Facing'],   inv.inputs[1])
    nt.links.new(inv.outputs[0],          mixD.inputs[0])
    nt.links.new(bsdf.outputs['BSDF'],    mixD.inputs[1])
    nt.links.new(nightE.outputs['Emission'], mixD.inputs[2])
    nt.links.new(fres.outputs['Factor'],  crAtm.inputs['Factor'])
    nt.links.new(crAtm.outputs['Color'],  atmE.inputs['Strength'])
    nt.links.new(mixD.outputs[0],         addS.inputs[0])
    nt.links.new(atmE.outputs['Emission'], addS.inputs[1])
    nt.links.new(addS.outputs[0],         out.inputs['Surface'])
    print("[mat] Earth_S3 → NASA Blue Marble 8K + clouds + night lights + atmosphere")

def textured_mars():
    """Photoreal Mars: USGS/SSScope 8K color map + bump from same."""
    mat = bpy.data.materials.get("Mars_S3") or bpy.data.materials.new("Mars_S3")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)

    out  = nt.nodes.new('ShaderNodeOutputMaterial'); out.location  = (1000, 0)
    addS = nt.nodes.new('ShaderNodeAddShader');      addS.location = (800, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (450, 100)
    atmE = nt.nodes.new('ShaderNodeEmission');       atmE.location = (450, -250)
    coord= nt.nodes.new('ShaderNodeTexCoord');       coord.location= (-700, 0)
    mapn = nt.nodes.new('ShaderNodeMapping');        mapn.location = (-500, 0)
    tex  = nt.nodes.new('ShaderNodeTexImage');       tex.location  = (-300, 100)
    bump = nt.nodes.new('ShaderNodeBump');           bump.location = (200, -100)

    img = _img(MARS_COLOR)
    if img: tex.image = img

    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value  = 0.0

    bump.inputs['Strength'].default_value = 0.4
    bump.inputs['Distance'].default_value = 0.015

    # Atmosphere rim (orange Martian sky color)
    fres = nt.nodes.new('ShaderNodeFresnel'); fres.location = (0, -250)
    fres.inputs['IOR'].default_value = 1.025
    crAtm = nt.nodes.new('ShaderNodeValToRGB'); crAtm.location = (200, -250)
    crAtm.color_ramp.elements[0].position = 0.62
    crAtm.color_ramp.elements[0].color    = (0, 0, 0, 1)
    crAtm.color_ramp.elements[1].position = 0.94
    crAtm.color_ramp.elements[1].color    = (1, 1, 1, 1)
    atmE.inputs['Color'].default_value    = (0.95, 0.45, 0.16, 1)
    atmE.inputs['Strength'].default_value = 3.2

    nt.links.new(coord.outputs['UV'],   mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'],   bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'],   bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(fres.outputs['Factor'], crAtm.inputs['Factor'])
    nt.links.new(crAtm.outputs['Color'], atmE.inputs['Strength'])
    nt.links.new(bsdf.outputs['BSDF'],   addS.inputs[0])
    nt.links.new(atmE.outputs['Emission'], addS.inputs[1])
    nt.links.new(addS.outputs[0],        out.inputs['Surface'])
    print("[mat] Mars_S3 → 8K USGS color + bump + orange atmosphere")

def space_hdri():
    """Replace procedural world with real PolyHaven space HDRI."""
    img = _img(SPACE_HDRI)
    if not img:
        print("[world] HDRI missing, keeping procedural"); return
    try: img.colorspace_settings.name = 'Linear'
    except: pass

    w = bpy.context.scene.world
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)

    out  = nt.nodes.new('ShaderNodeOutputWorld');  out.location  = (700, 0)
    bg   = nt.nodes.new('ShaderNodeBackground');   bg.location   = (500, 0)
    env  = nt.nodes.new('ShaderNodeTexEnvironment'); env.location= (-100, 0)
    env.image = img
    mapn = nt.nodes.new('ShaderNodeMapping');      mapn.location = (-350, 0)
    coord= nt.nodes.new('ShaderNodeTexCoord');     coord.location= (-600, 0)

    bg.inputs['Strength'].default_value = 0.18    # dim, just enough for star reflection

    nt.links.new(coord.outputs['Generated'], mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'],     env.inputs['Vector'])
    nt.links.new(env.outputs['Color'],       bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'],   out.inputs['Surface'])
    print(f"[world] HDRI → {os.path.basename(SPACE_HDRI)} (real Milky Way + stars)")

textured_earth()
textured_mars()
space_hdri()
print("[xyon_textured_planets] ✓ NASA Blue Marble + Mars + space HDRI applied")
