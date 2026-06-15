# xyon_anim.py  ---- XYON-Locket Mark1 : Earth->Mars concept film (procedural animation)
# Marvel-enhanced: camera shake on thrust, dramatic pull-outs, cinematic pacing
import bpy, math

F_START,F_END=1,3600
CAM=[(0.42,(-15,-13,8)),(0.49,(-13,-15,9)),(0.58,(-18,-9,7)),(0.70,(-17,-8,7)),
     (0.84,(-20,-12,9)),(0.92,(-24,-13,10)),(1.0,(14,-26,15))]
EF=[(0.255,((0,16,-78),17.5)),(0.44,((0,16,-78),17.5)),
    (0.50,((28,20,-30),3.5)),(0.58,((55,34,-20),1.4)),(0.66,((80,48,-16),0.7))]
MARS_S=[(0.52,0.25),(0.80,1.3),(0.90,2.2),(1.0,2.6)]
MARS_P=[(0.52,(64,0,-6)),(0.82,(30,2,-5)),(0.92,(20,3,-5)),(1.0,(15,3,-6))]
MOD_ST={"ModA":(-7.0,1.6,0.6),"ModB":(1.6,-3.6,1.3),"ModC":(7.6,4.2,-1.6)}
MOD_FN={"ModA":(-5.0,0,0),"ModB":(0.0,0,0),"ModC":(5.0,0,0)}

def _cl(x): return 0.0 if x<0 else (1.0 if x>1 else x)
def _sm(x): x=_cl(x); return x*x*(3-2*x)
def _tr(p,pts):
    if p<=pts[0][0]: return pts[0][1]
    if p>=pts[-1][0]: return pts[-1][1]
    for i in range(len(pts)-1):
        a,b=pts[i],pts[i+1]
        if a[0]<=p<=b[0]: return a[1]+(b[1]-a[1])*_sm((p-a[0])/(b[0]-a[0]))
    return pts[-1][1]
def _vt(p,pts): return [_tr(p,[(q[0],q[1][k]) for q in pts]) for k in range(3)]
def _ef(p):
    if p<=EF[0][0]: return EF[0][1]
    if p>=EF[-1][0]: return EF[-1][1]
    for i in range(len(EF)-1):
        p0,p1=EF[i][0],EF[i+1][0]
        if p0<=p<=p1:
            t=_sm((p-p0)/(p1-p0)); v0,v1=EF[i][1],EF[i+1][1]
            return (tuple(v0[0][k]+(v1[0][k]-v0[0][k])*t for k in range(3)), v0[1]+(v1[1]-v0[1])*t)
    return EF[-1][1]
def _thr(p):
    if p<0.058: return 0.0
    if p<0.080: return _cl((p-0.058)/0.022)
    if p<0.190: return 0.74 if 0.105<p<0.155 else 1.0
    if p<0.235: return _cl((0.235-p)/0.045)
    if 0.440<=p<0.490: return 1.0
    if 0.620<=p<0.638: return 0.5
    if 0.850<=p<0.925: return 1.0
    if 0.925<=p<0.940: return _cl((0.940-p)/0.015)
    return 0.0
def _hide(o,h):
    o.hide_render=h; o.hide_viewport=h
    for c in o.children: _hide(c,h)

# ── Marvel-style camera shake ─────────────────────────────────────────
# Deterministic pseudo-random noise (no random module needed)
def _noise(f, seed=0):
    """Simple smooth noise for camera shake — deterministic per frame."""
    s = f * 0.317 + seed * 7.391
    return math.sin(s) * math.cos(s * 1.618) * math.sin(s * 0.577 + seed)

def _shake(f, thr, p):
    """Return (dx, dy, dz) camera shake offset based on thrust and altitude."""
    if thr < 0.01:
        return 0.0, 0.0, 0.0
    alt_factor = _cl(1.0 - p / 0.18)
    intensity = thr * alt_factor
    hi = 0.12 * intensity
    lo = 0.06 * intensity
    dx = hi * _noise(f, 0) + lo * _noise(f * 0.15, 1)
    dy = hi * _noise(f, 2) + lo * _noise(f * 0.13, 3)
    dz = hi * _noise(f, 4) * 0.5
    return dx, dy, dz

# ── Engine glow point light (First Man: orange fire illuminates rocket from below) ──
def _ensure_eng_light():
    nm = "EngineGlow"
    if nm not in bpy.data.objects:
        try:
            ld = bpy.data.lights.new(name=nm, type='POINT')
            ld.color = (1.0, 0.52, 0.12)   # saturated orange-flame
            ld.energy = 80000
            ld.shadow_soft_size = 2.5
            lo = bpy.data.objects.new(name=nm, object_data=ld)
            bpy.context.scene.collection.objects.link(lo)
            print(f"[xyon] created {nm}")
        except Exception as e:
            print(f"[xyon] eng light warn: {e}")
    return bpy.data.objects.get(nm)

_ENG = _ensure_eng_light()

def mars_anim(scene,*a):
    try:
        O=bpy.data.objects
        f=scene.frame_current; p=_cl((f-F_START)/(F_END-F_START))
        r=O["Rocket"]; pl=O["Plume"]; cam=O["Camera"]; tg=O["CamTarget"]; mars=O["Mars"]
        thr=_thr(p); on=thr>0.01; DOCK=0.255<=p<0.40
        # ── Launch geometry vs Assembled Ship swap ──
        # p<0.40: launch+docking phase → XLM_* visible, AssembledShip hidden
        # p>=0.40: post-docking → AssembledShip visible, XLM_* hidden
        ship = O.get("AssembledShip")
        if ship is not None:
            if p >= 0.40:
                ship.hide_render = False; ship.hide_viewport = False
                # Hide individual launch geometry on Rocket
                for c in r.children:
                    if c.name.startswith(("XLM_","Rocket_Eng","Leg_")):
                        c.hide_render = True; c.hide_viewport = True
                # Position ship to match Rocket position (already parented, identity offset)
            else:
                ship.hide_render = True; ship.hide_viewport = True
                # Show individual launch geometry
                for c in r.children:
                    if c.name.startswith(("XLM_","Rocket_Eng","Leg_")):
                        c.hide_render = False; c.hide_viewport = False
        if p<0.255:
            # Realistic gravity turn: vertical lift-off → delayed pitch-over.
            # In real launches the rocket holds vertical for ~10s, then begins
            # gravity turn as aerodynamic pressure decreases. We model that
            # with a delayed-smoothstep on pitch.
            pa=_cl((p-0.08)/0.155)
            # Altitude: integrate Tsiolkovsky-like accelerating thrust against
            # constant gravity. pow(pa,1.7) is close to the analytic shape of
            # constant-thrust + decreasing-mass + constant-gravity.
            climb=260*math.pow(pa,1.7)
            # Downrange velocity only builds AFTER gravity turn begins (pa>0.18)
            down=95*_sm(_cl((pa-0.18)/0.62))
            # Pitch-over: delayed start (pa>0.12) → smooth ramp to 78° for orbit
            pitch=math.radians(78*_sm(_cl((pa-0.12)/0.55)))
            r.location=(down,0,climb); r.rotation_euler=(0,pitch,0); skyT=_cl(200*math.pow(pa,1.7)/85); _hide(r,False)
            for nm in MOD_FN: _hide(O[nm],True)
        elif DOCK:
            skyT=1.0; _hide(r,True); dp=_sm(_cl((p-0.27)/0.115)); wob=1-dp
            for nm in MOD_FN:
                s=MOD_ST[nm]; fn=MOD_FN[nm]; ph=hash(nm)%10; o=O[nm]
                o.location=(s[0]+(fn[0]-s[0])*dp, s[1]+(fn[1]-s[1])*dp+wob*0.4*math.sin(f*0.02+ph),
                            s[2]+(fn[2]-s[2])*dp+wob*0.3*math.cos(f*0.018+ph))
                o.rotation_euler=(0,math.radians(90),0); _hide(o,False)
        else:
            r.location=(0,0,0); skyT=1.0; r.rotation_euler=(math.radians(4*math.sin(f*0.004)),
                math.radians(90) if p<0.845 else math.radians(-90),0); _hide(r,False)
            for nm in MOD_FN: _hide(O[nm],True)
        if on:
            if p>=0.255: wid=0.8+0.25*thr; ln=0.5+thr*0.9
            else:
                a2=_cl((200*math.pow(_cl((p-0.08)/0.155),1.7)-40)/120); wid=1.0+0.6*a2; ln=0.45+thr*0.9
            pl.scale=(wid,wid,ln*(1+0.05*math.sin(f*3.1))); _hide(pl,False)
        else:
            pl.scale=(0.0001,)*3; _hide(pl,True)

        # ── Camera positioning with Marvel-style shake ────────────────
        sx, sy, sz = _shake(f, thr, p)

        if p<0.030:
            # Wide pad establishing shot — slow push-in
            q=_sm(_cl(p/0.030)); base_loc=(9+(7.0-9)*q,-10+1.5*q,2.0+1.2*q)
            cam.location=(base_loc[0]+sx, base_loc[1]+sy, base_loc[2]+sz)
            tg.location=(0,0,4.5)
        elif p<0.080:
            # Engine close-up — classic ignition shot (First Man / Apollo style)
            # Camera right next to engine bells, looking up at them
            t=_sm(_cl((p-0.030)/0.050))
            # Move from low-front position pulling slightly back as engines roar to life
            cx=1.8+0.8*t; cy=-2.0-0.6*t; cz=-0.45+0.55*t
            # Reduced shake during cinematic close-up
            cam.location=(cx+sx*0.4, cy+sy*0.4, cz+sz*0.4)
            tg.location=(0,0,-0.45+0.4*t)   # tracks engine area, drifts up to rocket body
        elif p<0.255:
            pa=_cl((p-0.08)/0.155); az=math.radians(35); dist=16+40*_sm(pa); el=math.radians(7+20*_sm(pa))
            tx,tz=r.location.x,r.location.z+3.5
            base_loc=(tx+math.cos(az)*dist*math.cos(el),math.sin(az)*dist*math.cos(el),tz+math.sin(el)*dist)
            cam.location=(base_loc[0]+sx, base_loc[1]+sy, base_loc[2]+sz)
            tg.location=(tx,0,tz)
        elif DOCK:
            dp=_cl((p-0.255)/0.145); az=math.radians(248+48*dp); el=math.radians(18); dist=18-3*dp
            cam.location=(math.cos(az)*dist*math.cos(el),math.sin(az)*dist*math.cos(el),1.2+math.sin(el)*dist)
            tg.location=(0,0,0.5)
        else:
            base=_vt(p,CAM)
            cam.location=(base[0]+0.3*math.sin(f*0.017)+sx, base[1]+0.3*math.cos(f*0.013)+sy, base[2]+0.2*math.sin(f*0.011)+sz)
            tg.location=(0,0,_tr(p,[(0.42,2.6),(0.6,2.5),(1.0,2.2)]))

        # World HDRI: dim at ground (atmosphere absorbs stars), full in space
        for nd in scene.world.node_tree.nodes:
            if nd.type=='BACKGROUND': nd.inputs["Strength"].default_value=0.05+0.55*skyT
        for nd in bpy.data.materials["StarsMat"].node_tree.nodes:
            if nd.type=='EMISSION': nd.inputs["Strength"].default_value=0.2+3.0*skyT
        # Cycles physical units: sun stronger in vacuum (no atmospheric absorption)
        # 60 W/m² ground-equivalent → 88 W/m² space (matches real solar constant ratio)
        O["Sun"].data.energy=60+28*skyT
        O["KeyArea"].data.energy=max(6000,(60000 if DOCK else 40000)*skyT)
        O["RimArea"].data.energy=max(3000,(30000 if DOCK else 18000)*skyT)
        # ── Landing legs: deploy pre-launch + Mars landing ─────────────
        # Falcon-9-style: stowed during flight, deploy for touchdown.
        if p < 0.05:
            leg_deploy = 1.0          # pre-launch: standing on legs
        elif p > 0.92:
            leg_deploy = _cl((p - 0.92) / 0.035)  # Mars: deploy over ~150 frames
        else:
            leg_deploy = 0.0          # in-flight: stowed
        leg_y = math.radians(-78 + 108 * leg_deploy)   # -78°→+30°
        for i in range(4):
            h = O.get(f"Leg_{i}_hinge")
            if h:
                az = math.radians(i * 90)
                h.rotation_euler = (0, leg_y, az)
        # Engine glow — First Man style: orange light from below during thrust
        if _ENG:
            if on:
                rx,ry,rz=r.location.x,r.location.y,r.location.z
                _ENG.location=(rx,ry,rz-2.0)
                _ENG.data.energy=80000*thr*(1+0.08*_noise(f,9))
                _hide(_ENG,False)
            else:
                _ENG.data.energy=0; _hide(_ENG,True)
        _hide(O["Pad"],not(p<0.255)); _hide(O["EarthBig"],not(p<0.255))
        ef_on=0.255<=p<0.66; _hide(O["EarthFar"],not ef_on)
        if ef_on:
            pos,s=_ef(p); O["EarthFar"].location=pos; O["EarthFar"].scale=(s,s,s)
        sm_=p>=0.50; _hide(mars,not sm_)
        if sm_:
            ss=_tr(p,MARS_S); mars.scale=(ss,ss,ss); mars.location=_vt(p,MARS_P)
        ttl=p>=0.955; O["Title"].hide_render=not ttl; O["Title"].hide_viewport=not ttl
    except Exception as e:
        print("anim err",e)

h=bpy.app.handlers.frame_change_pre
for fn in list(h):
    if getattr(fn,'__name__','')=='mars_anim': h.remove(fn)
h.append(mars_anim)
bpy.context.scene.frame_set(bpy.context.scene.frame_start)
print("[xyon] mars_anim handler registered. frames", F_START, "-", F_END)
