# xyon_enhance.py — Cycles + Metal GPU, movie-grade settings (Blender 5.1)
import bpy, math

def setup_cinematic(scene=None):
    if scene is None:
        scene = bpy.context.scene

    scene.render.engine = 'CYCLES'

    # ── Resolution / fps lock ────────────────────────────────────────
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode  = 'RGB'
    scene.render.image_settings.compression = 15

    # ── Metal GPU + CPU hybrid (M1 max throughput) ───────────────────
    # Strategy: enable both CPU AND GPU devices simultaneously so Cycles
    # splits tiles between them. With persistent_data + adaptive sampling,
    # the M1's 8 perf cores + 7 GPU cores all crunch in parallel.
    try:
        prefs  = bpy.context.preferences
        cprefs = prefs.addons['cycles'].preferences
        cprefs.compute_device_type = 'METAL'
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = True           # enable EVERYTHING
            print(f"[enhance] device ON: {dev.name} ({dev.type})")
        scene.cycles.device = 'GPU'  # 'GPU' uses all enabled compute devices
        # Tile size: GPU prefers large tiles (2048), CPU prefers small (64).
        # Cycles auto-tunes per device when both active; set GPU-friendly default.
        try:
            scene.cycles.tile_size = 2048
        except Exception: pass
        # Use background/auto for CPU threads (all 8 cores)
        try:
            scene.render.threads_mode = 'AUTO'
        except Exception: pass
    except Exception as e:
        print(f"[enhance] GPU warn: {e}")
        scene.cycles.device = 'CPU'

    # ── Samples: 40spp adaptive + OIDN (downscaled from 48 for stability) ──
    scene.cycles.samples = 40
    try:
        scene.cycles.use_adaptive_sampling  = True
        scene.cycles.adaptive_threshold     = 0.004
        scene.cycles.adaptive_min_samples   = 10
    except Exception: pass
    # IMPORTANT: persistent_data OFF — was causing GPU OOM at frame 1545+
    # (STL 38K verts + 8K Earth/Mars textures held in VRAM forever).
    # Per-frame free/reload is slower but won't crash on 8GB Metal.
    try:    scene.render.use_persistent_data = False
    except Exception: pass
    # Light Tree: better sampling when scene has many lights
    try:    scene.cycles.use_light_tree = True
    except Exception: pass
    # Volumetric quality (reduced — was contributing to memory pressure)
    try:
        scene.cycles.volume_step_rate     = 0.8
        scene.cycles.volume_max_steps     = 128
    except Exception: pass
    # Texture cache size limit (in MB) — keeps high-res textures from blowing VRAM
    try:    scene.cycles.texture_cache_size = 2048
    except Exception: pass

    # ── OIDN denoising — full quality (albedo + normal guides) ───────
    try:
        scene.cycles.use_denoising          = True
        scene.cycles.denoiser               = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        scene.cycles.denoising_prefilter    = 'ACCURATE'
    except Exception: pass

    # ── Light bounces — maximized for cinematic metal reflections ────
    try:
        scene.cycles.max_bounces          = 12
        scene.cycles.diffuse_bounces      = 4
        scene.cycles.glossy_bounces       = 10   # metal reflections are key
        scene.cycles.transmission_bounces = 4
        scene.cycles.volume_bounces       = 2
        scene.cycles.transparent_max_bounces = 8
    except Exception: pass

    # ── Firefly clamp (prevents hot pixels from 8spp) ────────────────
    try:
        scene.cycles.sample_clamp_indirect = 5.0
        scene.cycles.sample_clamp_direct   = 0.0   # keep direct light accurate
    except Exception: pass

    # ── Motion blur ───────────────────────────────────────────────────
    try:
        scene.render.use_motion_blur     = True
        scene.render.motion_blur_shutter = 0.5
    except Exception: pass

    # ── Color management — AgX Punchy ────────────────────────────────
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look           = 'AgX - Punchy'
    scene.view_settings.exposure       = 1.0   # balanced: engine glow + boosted sun handles brightness
    scene.view_settings.gamma          = 1.0

    # ── Sun: visible as an emission plane + corona (HDR lens flare source) ──
    try:
        sun_obj = bpy.data.objects.get("Sun")
        if sun_obj:
            # Set sun direction & boost angular size for soft shadows
            try: sun_obj.data.angle = 0.0095  # ~0.54° apparent diameter (true solar)
            except: pass
        # Add a glowing emitter plane far in the direction of the sun
        if "SunDisc" not in bpy.data.objects:
            bpy.ops.mesh.primitive_plane_add(size=400)
            disc = bpy.context.object
            disc.name = "SunDisc"
            # Position far away in the direction the sun light points
            # Sun light points from Z+ down to scene by default — put disc far +Z
            disc.location = (-2500, 1500, 1800)
            disc.rotation_euler = (math.radians(40), math.radians(-25), 0)
            m = bpy.data.materials.new("SunDiscMat"); m.use_nodes = True
            nt = m.node_tree
            for n in list(nt.nodes): nt.nodes.remove(n)
            out_ = nt.nodes.new('ShaderNodeOutputMaterial'); out_.location=(300,0)
            em   = nt.nodes.new('ShaderNodeEmission');       em.location  =(100,0)
            em.inputs['Color'].default_value    = (1.0, 0.96, 0.88, 1)
            em.inputs['Strength'].default_value = 600.0  # very bright HDR
            # circular fade via dot of normal vs view
            geo  = nt.nodes.new('ShaderNodeNewGeometry');   geo.location=(-700,0)
            tx_c = nt.nodes.new('ShaderNodeTexCoord');      tx_c.location=(-700,200)
            sep  = nt.nodes.new('ShaderNodeSeparateXYZ');   sep.location =(-500,200)
            mul1 = nt.nodes.new('ShaderNodeMath'); mul1.operation='MULTIPLY'; mul1.location=(-300,200)
            mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation='MULTIPLY'; mul2.location=(-300,50)
            add_ = nt.nodes.new('ShaderNodeMath'); add_.operation='ADD';      add_.location=(-100,150)
            cr   = nt.nodes.new('ShaderNodeValToRGB');     cr.location  =(60,150)
            cr.color_ramp.elements[0].position=0.45; cr.color_ramp.elements[0].color=(1,1,1,1)
            cr.color_ramp.elements[1].position=0.55; cr.color_ramp.elements[1].color=(0,0,0,1)
            tr   = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.location=(100,-200)
            mix  = nt.nodes.new('ShaderNodeMixShader');     mix.location=(300,-50)
            nt.links.new(tx_c.outputs['Object'], sep.inputs[0])
            nt.links.new(sep.outputs['X'], mul1.inputs[0]); nt.links.new(sep.outputs['X'], mul1.inputs[1])
            nt.links.new(sep.outputs['Y'], mul2.inputs[0]); nt.links.new(sep.outputs['Y'], mul2.inputs[1])
            nt.links.new(mul1.outputs[0], add_.inputs[0]); nt.links.new(mul2.outputs[0], add_.inputs[1])
            nt.links.new(add_.outputs[0], cr.inputs['Factor'])
            nt.links.new(cr.outputs['Color'], mix.inputs[0])
            nt.links.new(tr.outputs['BSDF'],  mix.inputs[1])
            nt.links.new(em.outputs['Emission'], mix.inputs[2])
            nt.links.new(mix.outputs[0], out_.inputs['Surface'])
            m.blend_method = 'BLEND'
            disc.data.materials.clear(); disc.data.materials.append(m)
            print("[enhance] SunDisc → 600-strength HDR emitter (lens-flare source)")
    except Exception as e:
        print(f"[enhance] SunDisc warn: {e}")

    # ── World: procedural deep-space HDRI for true PBR reflections ────
    #    Without an HDRI to reflect, metal looks fake (test rendered like
    #    plastic). This builds a faint star field + soft horizon glow so
    #    the rocket body picks up Mk42-style environment reflections.
    try:
        w = scene.world
        w.use_nodes = True
        nt = w.node_tree
        for n in list(nt.nodes): nt.nodes.remove(n)

        out = nt.nodes.new('ShaderNodeOutputWorld'); out.location = (900, 0)
        bg  = nt.nodes.new('ShaderNodeBackground');  bg.location  = (700, 0)
        mix = nt.nodes.new('ShaderNodeMixShader');   mix.location = (500, 0)

        # Star background (very dim emission)
        bg_stars = nt.nodes.new('ShaderNodeBackground'); bg_stars.location = (300, 100)
        bg_stars.inputs['Color'].default_value    = (0.002, 0.003, 0.006, 1)
        bg_stars.inputs['Strength'].default_value = 1.0

        # Faint star noise on top — gives reflection something to pick up
        tex_coord = nt.nodes.new('ShaderNodeTexCoord'); tex_coord.location = (-700, 200)
        mapping   = nt.nodes.new('ShaderNodeMapping');   mapping.location   = (-500, 200)
        noise_st  = nt.nodes.new('ShaderNodeTexNoise');  noise_st.location  = (-300, 200)
        noise_st.inputs['Scale'].default_value      = 1200
        noise_st.inputs['Detail'].default_value     = 2
        noise_st.inputs['Roughness'].default_value  = 0.7
        ramp_st   = nt.nodes.new('ShaderNodeValToRGB'); ramp_st.location   = (-100, 200)
        ramp_st.color_ramp.elements[0].position = 0.74
        ramp_st.color_ramp.elements[0].color    = (0, 0, 0, 1)
        ramp_st.color_ramp.elements[1].position = 0.80
        ramp_st.color_ramp.elements[1].color    = (12, 12, 14, 1)   # HDR > 1 for sparkle

        bg_sparkle = nt.nodes.new('ShaderNodeBackground'); bg_sparkle.location = (300, -100)
        bg_sparkle.inputs['Strength'].default_value = 1.0

        add_w = nt.nodes.new('ShaderNodeAddShader'); add_w.location = (550, 50)

        nt.links.new(tex_coord.outputs['Generated'], mapping.inputs['Vector'])
        nt.links.new(mapping.outputs['Vector'],      noise_st.inputs['Vector'])
        nt.links.new(noise_st.outputs['Factor'],     ramp_st.inputs['Factor'])
        nt.links.new(ramp_st.outputs['Color'],       bg_sparkle.inputs['Color'])
        nt.links.new(bg_stars.outputs['Background'], add_w.inputs[0])
        nt.links.new(bg_sparkle.outputs['Background'],add_w.inputs[1])
        nt.links.new(add_w.outputs['Shader'],        out.inputs['Surface'])
        print("[enhance] world → procedural deep-space HDRI (stars + sparkle)")
    except Exception as e:
        print(f"[enhance] world HDRI warn: {e}")

    # ── Camera DOF f/2.8 ──────────────────────────────────────────────
    cam_obj = bpy.data.objects.get("Camera")
    if cam_obj and cam_obj.type == 'CAMERA':
        cam = cam_obj.data
        cam.dof.use_dof        = True
        cam.dof.aperture_fstop = 2.8
        focus = bpy.data.objects.get("CamTarget") or bpy.data.objects.get("Rocket")
        if focus:
            cam.dof.focus_object = focus

    print("[xyon_enhance] ✓ Cycles+Metal 8spp | OIDN ACCURATE | glossy×10 | clamp | AgX-Punchy")

def setup_compositor(scene=None):
    """Build a real-time Cycles compositor: glare (bloom + ghosts + streaks)
    + chromatic aberration on the rendered image. ffmpeg post adds film
    grain + grade on top, but the bloom needs to be HDR-aware = in Blender."""
    if scene is None:
        scene = bpy.context.scene
    try:
        scene.use_nodes = True
        scene.render.use_compositing = True
        nt = scene.node_tree
        if nt is None:
            print("[enhance] compositor: scene.node_tree is None — skipped")
            return
        for n in list(nt.nodes): nt.nodes.remove(n)
    except AttributeError as e:
        print(f"[enhance] compositor unavailable in this build: {e} — skipping (ffmpeg post will handle bloom)")
        return

    rl  = nt.nodes.new('CompositorNodeRLayers'); rl.location  = (-600, 0)
    cmp = nt.nodes.new('CompositorNodeComposite');cmp.location = ( 900, 0)
    vw  = nt.nodes.new('CompositorNodeViewer');   vw.location  = ( 900,-200)

    # ── Bloom (fog glow for soft halo on bright pixels) ──────────────
    glare_b = nt.nodes.new('CompositorNodeGlare');  glare_b.location = (-200, 200)
    glare_b.glare_type = 'FOG_GLOW'
    try: glare_b.quality = 'HIGH'
    except: pass
    try: glare_b.size = 9              # large halo
    except: pass
    try: glare_b.threshold = 1.0
    except: pass
    try: glare_b.mix = 0.0
    except: pass

    # ── Streak / anamorphic lens flare from engine fire ──────────────
    glare_s = nt.nodes.new('CompositorNodeGlare');  glare_s.location = (-200, -50)
    glare_s.glare_type = 'STREAKS'
    try: glare_s.iterations = 4
    except: pass
    try: glare_s.threshold = 1.5
    except: pass
    try: glare_s.streaks = 4
    except: pass
    try: glare_s.fade = 0.92
    except: pass
    try: glare_s.angle_offset = 0
    except: pass

    add1 = nt.nodes.new('CompositorNodeMixRGB'); add1.location = (50, 100); add1.blend_type='ADD'
    add1.inputs[0].default_value = 0.32

    add2 = nt.nodes.new('CompositorNodeMixRGB'); add2.location = (250, 50); add2.blend_type='ADD'
    add2.inputs[0].default_value = 0.18

    # ── Chromatic aberration (subtle Mk42 lens feel) ─────────────────
    lens = nt.nodes.new('CompositorNodeLensdist'); lens.location = (450, 0)
    try: lens.inputs['Dispersion'].default_value = 0.008
    except: pass

    # ── Final color: subtle teal-orange via curves in shader ─────────
    crv = nt.nodes.new('CompositorNodeCurveRGB'); crv.location = (650, 0)
    # leave at default linear; ffmpeg handles grade

    nt.links.new(rl.outputs['Image'],   glare_b.inputs['Image'])
    nt.links.new(rl.outputs['Image'],   glare_s.inputs['Image'])
    nt.links.new(rl.outputs['Image'],   add1.inputs[1])
    nt.links.new(glare_b.outputs['Image'], add1.inputs[2])
    nt.links.new(add1.outputs['Image'], add2.inputs[1])
    nt.links.new(glare_s.outputs['Image'], add2.inputs[2])
    nt.links.new(add2.outputs['Image'], lens.inputs['Image'])
    nt.links.new(lens.outputs['Image'], crv.inputs['Image'])
    nt.links.new(crv.outputs['Image'],  cmp.inputs['Image'])
    nt.links.new(crv.outputs['Image'],  vw.inputs['Image'])
    print("[enhance] compositor → fog glow + streaks + chromatic abr.")

setup_cinematic()
setup_compositor()
