"""Move library. Poses are relative world-axis rotations (degrees); negative X = limb forward, torso +X = lean forward.
Attack timing follows anticipation -> fast acceleration -> held impact -> follow-through -> recovery."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
os.environ.setdefault('RIG', os.path.join(HERE, 'fighter_rig.blend')); sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, sys.argv[:1]
from animate import *          # FK solver, pose helpers and the first 16 moves
sys.argv = _argv
from mathutils import Vector, Quaternion
S, C, PI = math.sin, math.cos, math.pi
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def ramp(t, a, b): return smooth(clamp((t - a) / (b - a)))

def sprint(t):
    P = gait(t, .46, 68, 128, 82, 36, True); P['air'] = P.get('air', 0) * 1.4; P['mouth'] = 'yell'
    P.update(hair(58 + 7 * S(27 * t), 26 + 9 * S(27 * t - 1), 20 + 12 * S(27 * t - 2), 3 * S(13 * t))); return P
# ---- punches: hooks
HK_R0 = pose(strike_stance(-46), armR((30, 70, -20), (-80, 0, 0)), armL((-55, -20, 0), (-110, 0, -20)))
HK_R = pose(strike_stance(52), armR((0, 88, 68), (-88, 0, 0)), armL((28, -30, 0), (-125, 0, -10)), hair(16, 10, 8, -14), y=-.2, mouth='yell', hit='R')
HK_L0 = pose(strike_stance(46), armL((30, -70, 20), (-80, 0, 0)), armR((-55, 20, 0), (-110, 0, 20)))
HK_L = pose(strike_stance(-52), armL((0, -88, -68), (-88, 0, 0)), armR((28, 30, 0), (-125, 0, 10)), hair(16, 10, 8, 14), y=-.2, mouth='yell', hit='L')
hooks = keys((0, G), (.28, HK_R0), (.40, HK_R, 'snap'), (.62, pose(HK_R, Torso=(10, 0, 62))), (.9, HK_L0), (1.02, HK_L, 'snap'), (1.26, pose(HK_L, Torso=(10, 0, -62))), (1.7, G))
# ---- spinning kick: the hips turn a full revolution with the leg extended
SPIN_LOAD = pose(CROUCH, armL((-30, -30, 0), (-90, 0, 0)), armR((20, 40, 0), (-90, 0, 0)), Torso=(14, 0, -40), Head=(-8, 0, 36))
SPIN = pose(STAND, legs((-8, -96, 0), (4, 0, 0), (-30, 10, 0), (95, 0, 0)), armL((30, -45, 0), (-40, 0, 0)), armR((-40, 70, 0), (-60, 0, 0)), hair(20, 16, 14, -22), Torso=(0, 24, 0), Head=(0, -18, 0), flat=0.0, free=1.0, air=.75, mouth='yell')
def spinkick(t):
    P = keys((0, G), (.35, SPIN_LOAD), (.55, pose(SPIN, air=.55), 'snap'), (1.0, SPIN), (1.2, pose(CROUCH, hair(36, 20, 14), Torso=(30, 0, 30)), 'l'), (1.7, G))(t)
    u = clamp((t - .42) / .68); P['yaw'] = -360 * smooth(u); P['hit'] = 'footL' if .66 < t < .92 else ''
    if .45 < t < 1.1: P.update(hair(34, 22 + 6 * S(20 * t), 20 + 8 * S(20 * t - 1), -26))
    return P
# ---- counter-attack: slip the blow, step inside, body shot + uppercut
SLIP = pose(BLOCK, legs((-30, -34, 0), (70, 20, 0), (-10, 40, 0), (30, -24, 0)), Torso=(22, -34, -26), Head=(-10, 26, 22), x=.45, mouth='', hit='')
BODY = pose(CROUCH, armR((-62, 6, 0), (-28, 0, 0)), armL((34, -30, 0), (-120, 0, -10)), Torso=(30, 0, 40), Head=(-20, 0, -34), y=-.35, x=.2, mouth='yell', hit='R')
counter = keys((0, BLOCK), (.18, SLIP, 'snap'), (.42, SLIP), (.55, BODY, 'snap'), (.74, BODY), (.92, pose(UP0, y=-.35)), (1.06, pose(UP1, y=-.45, free=0.0, air=.5, hit='R'), 'snap'), (1.4, pose(UP1, y=-.45, air=.7, hit='')), (1.75, pose(CROUCH, hair(40, 22, 14), y=-.4), 'l'), (2.3, G))
# ---- electric charged punch
ECH0 = pose(strike_stance(-48), armR((46, 26, 0), (-126, 0, 10)), armL((-70, -10, -20), (-30, 0, 0)), Head=(4, 0, 40))
EPUNCH = pose(strike_stance(48), legs((-58, -16, 0), (64, 8, 0), (34, 18, 0), (14, -10, 0)), armR((-92, 2, 14), (-2, 0, 0)), armL((48, -34, 0), (-100, 0, 0)), hair(48, 26, 22), Torso=(22, 0, 46), Head=(-12, 0, -40), y=-.55, mouth='yell')
epunch = keys((0, G), (.45, ECH0), (1.15, pose(ECH0, Torso=(14, 0, -56), Head=(2, 0, 46))), (1.29, EPUNCH, 'snap'), (1.8, pose(EPUNCH, y=-.66)), (2.3, G))
# ---- aerial combat
AIR_G = pose(G, legs((-40, -14, 0), (72, 4, 0), (-6, 16, 0), (46, -4, 0)), flat=0.0, free=1.0, air=0.0)
def air(p, **kw): return pose(AIR_G, p, **kw)
aerial = keys((0, AIR_G), (.16, air(pose(armR((30, 26, 0), (-125, 0, 0)), Torso=(0, 0, -24)))), (.28, air(pose(armR((-90, 4, 12), (-2, 0, 0)), Torso=(8, 0, 36), Head=(0, 0, -28)), hit='R', mouth='yell'), 'snap'),
              (.45, air(pose(armL((-90, -4, -12), (-2, 0, 0)), armR((30, 26, 0), (-125, 0, 0)), Torso=(8, 0, -36), Head=(0, 0, 28)), hit='L', mouth='yell'), 'snap'),
              (.66, air(pose(legs((-70, -10, 0), (115, 0, 0), (-6, 16, 0), (46, -4, 0)), Torso=(-6, 0, 14)))), (.80, air(pose(legs((-108, -6, 0), (4, 0, 0), (20, 16, 0), (70, -4, 0)), Torso=(-24, 0, 22), Head=(18, 0, -18)), hit='footL', mouth='yell'), 'snap'),
              (1.05, air(pose(hair(30, 16, 10), Hips=(-60, 0, 0)))), (1.2, air(pose(legs((-80, -10, 0), (90, 0, 0), (-80, 10, 0), (90, 0, 0)), Hips=(-190, 0, 0)))), (1.4, air(pose(legs((-80, -10, 0), (90, 0, 0), (-80, 10, 0), (90, 0, 0)), Hips=(-320, 0, 0))), 'l'), (1.6, AIR_G))
def aerial_flip(t):
    P = aerial(t)
    if 1.05 <= t <= 1.6:                                  # backflip driven as one continuous angle
        a = -360 * ramp(t, 1.0, 1.55); P['Hips'] = (a, 0, 0); P['Torso'] = (10, 0, 0)
    return P
# ---- dash
DASH = pose(STAND, legs((-64, -8, 0), (88, 0, 0), (38, 8, 0), (30, 0, 0)), armL((58, -18, 0), (-20, 0, 0)), armR((-30, 18, 0), (-118, 0, 0)), hair(64, 30, 22), Hips=(20, 0, 0), Torso=(26, 0, 0), Head=(-36, 0, 0), flat=0.0)
dash = keys((0, G), (.22, pose(CROUCH, Torso=(46, 0, 0))), (.3, DASH, 'snap'), (.75, DASH), (.95, pose(CROUCH, hair(-20, -10, -8), Torso=(8, 0, 0), y=0)), (1.4, G))
# ---- energy attacks: every one is preparation -> accumulation -> release -> dissipation
PRE = pose(G, armR((34, 22, 0), (-120, 0, 10)), Torso=(2, 0, -34), Head=(2, 0, 30), palms=1)
THROW = pose(strike_stance(34), armR((-92, 6, 16), (-3, 0, 0), (-30, 0, 0)), armL((26, -30, 0), (-110, 0, 0)), hair(20, 12, 8), y=-.12, palms=1, mouth='yell')
projectile = keys((0, G), (.3, PRE), (.62, pose(PRE, Torso=(6, 0, -44), Head=(0, 0, 40))), (.72, THROW, 'snap'), (1.0, THROW), (1.5, G))
def volley(side): return pose(strike_stance(30 if side == 'R' else -30), armR((-92, 6, 16), (-3, 0, 0), (-30, 0, 0)) if side == 'R' else armR((24, 30, 0), (-118, 0, 10)),
                              armL((-92, -6, -16), (-3, 0, 0), (-30, 0, 0)) if side == 'L' else armL((24, -30, 0), (-118, 0, -10)), hair(24, 16, 12, -6 if side == 'R' else 6), palms=1, mouth='yell', y=-.1)
def rapid(t, rate=.13):
    if t < .4: return mix(G, pose(strike_stance(0), palms=1), smooth(t / .4))
    if t > 2.0: return mix(pose(strike_stance(0), palms=1), G, ramp(t, 2.0, 2.5))
    k = (t - .4) / rate; i = int(k); a, b = ('R', 'L') if i % 2 == 0 else ('L', 'R'); P = mix(volley(b), volley(a), min(1, (k % 1) * 2.2)); P['palms'] = 1; P['mouth'] = 'yell'; return P
# "Solar Gate": arms sweep a full circle, cross above the head, gather at the hip, then push
GATE0 = pose(POWER, armL((0, -96, 0), (-6, 0, 0)), armR((0, 96, 0), (-6, 0, 0)), Torso=(-4, 0, 0), palms=1, mouth='')
GATE1 = pose(POWER, armL((-170, 14, 0), (-30, 0, 0)), armR((-170, -14, 0), (-30, 0, 0)), Torso=(-10, 0, 0), Head=(-20, 0, 0), palms=1, mouth='')
solarbeam = keys((0, G), (.5, GATE0), (1.0, GATE1), (1.55, CHG), (2.6, pose(CHG, Torso=(22, 0, -48), Head=(-12, 0, 44))), (2.74, FIRE, 'snap'), (4.3, pose(FIRE, y=.3)), (4.8, FIRE), (5.4, G))
SPH0 = pose(POWER, armL((-168, -26, 0), (-10, 0, 0)), armR((-168, 26, 0), (-10, 0, 0)), Torso=(-10, 0, 0), Head=(-24, 0, 0), palms=1, flat=1.0)
SPH1 = pose(CROUCH, armL((-52, -8, -10), (-12, 0, 0)), armR((-52, 8, 10), (-12, 0, 0)), Torso=(36, 0, 0), Head=(-24, 0, 0), palms=1, mouth='yell')
sphere = keys((0, G), (.5, SPH0), (1.8, pose(SPH0, Torso=(-20, 0, 0), Head=(-32, 0, 0), mouth='yell')), (2.05, SPH1, 'snap'), (2.7, SPH1), (3.3, G))
BARR = pose(BLOCK, armL((-80, 30, 0), (-60, 0, 0), (-60, 0, 0)), armR((-80, -30, 0), (-60, 0, 0), (-60, 0, 0)), Torso=(10, 0, 0), Head=(4, 0, 0), palms=1, mouth='', hit='')
barrier = keys((0, G), (.25, pose(G, armL((10, -60, 0), (-110, 0, 0)), armR((10, 60, 0), (-110, 0, 0)), palms=1)), (.45, BARR, 'snap'), (1.0, BARR), (1.12, pose(BARR, y=.2, mouth='yell'), 'snap'), (1.5, pose(BARR, y=.14)), (1.95, pose(BARR, armL((-20, -90, 0), (-10, 0, 0)), armR((-20, 90, 0), (-10, 0, 0)), Torso=(-8, 0, 0), mouth='yell'), 'snap'), (2.4, G))
def bombard(t):
    if t < .35: return air(pose(armL((-30, -40, 0), (-70, 0, 0)), armR((-30, 40, 0), (-70, 0, 0))), palms=1, Head=(18, 0, 0))
    k = (t - .35) / .16; i = int(k); u = min(1, (k % 1) * 2.4); R = i % 2 == 0
    def side(r): return air(pose(armR((-55, 8, 14), (-4, 0, 0), (-30, 0, 0)) if r else armR((10, 46, 0), (-115, 0, 0)), armL((-55, -8, -14), (-4, 0, 0), (-30, 0, 0)) if not r else armL((10, -46, 0), (-115, 0, 0))), palms=1, mouth='yell', Torso=(20, 0, 26 if r else -26), Head=(16, 0, -18 if r else 18))
    P = mix(side(not R), side(R), u); P['palms'] = 1; P['mouth'] = 'yell'; return P
CURL = air(pose(legs((-96, -10, 0), (118, 0, 0), (-90, 10, 0), (112, 0, 0)), armL((-60, 40, 0), (-104, 0, 0)), armR((-60, -40, 0), (-104, 0, 0))), Torso=(40, 0, 0), Head=(26, 0, 0))
SPREAD = air(pose(legs((-6, -40, 0), (12, 0, 0), (-6, 40, 0), (12, 0, 0)), armL((0, -108, 0), (-4, 0, 0)), armR((0, 108, 0), (-4, 0, 0))), Torso=(-16, 0, 0), Head=(-26, 0, 0), palms=1, mouth='yell')
omni = keys((0, AIR_G), (.4, CURL), (1.1, pose(CURL, Torso=(50, 0, 0))), (1.24, SPREAD, 'snap'), (2.1, SPREAD), (2.7, AIR_G))
# ---- ground impact landing and recovery
DIVE = pose(STAND, legs((10, -8, 0), (30, 0, 0), (-20, 8, 0), (70, 0, 0)), armR((-176, 8, 0), (-6, 0, 0)), armL((40, -30, 0), (-30, 0, 0)), hair(-30, -18, -12), Hips=(150, 0, 0), Head=(-60, 0, 0), flat=0.0, free=1.0, air=0.0, mouth='yell')
FALLFIST = pose(STAND, legs((-60, -18, 0), (80, 6, 0), (-20, 20, 0), (60, -6, 0)), armR((-140, 18, 0), (-50, 0, 0)), armL((-40, -70, 0), (-40, 0, 0)), hair(-24, -20, -14), Torso=(10, 0, 0), Head=(14, 0, 0), flat=0.0, free=1.0, air=0.0, mouth='yell')
LANDED = pose(STAND, legs((-92, -18, 0), (118, 6, 0), (6, 12, 0), (112, -4, 0)), armR((-48, 4, 0), (-6, 0, 0)), armL((44, -52, 0), (-30, 0, 0)), Torso=(44, 0, 8), Head=(-30, 0, 0), flat=0.55, hg=0.0, mouth='yell')
def land(t):
    P = keys((0, LANDED), (.7, pose(LANDED, Head=(-6, 0, 0), mouth='')), (1.35, pose(CROUCH, hair(10, 6, 4))), (2.0, G), (2.6, pose(G, Torso=(-6, 0, 0), Head=(8, 0, 0))))(t)
    if t < .55: P.update(hair(-26 + 80 * ramp(t, 0, .25) - 40 * ramp(t, .25, .55), -18 + 50 * ramp(t, .05, .3), -12 + 40 * ramp(t, .1, .4)))
    return P
def pplus(t):
    """the long power-up: plant feet, clench, contract, tremble, roar"""
    PLANT = pose(G, legs((-26, -34, 0), (38, 20, 0), (-26, 34, 0), (38, -20, 0)), armL((4, -28, 0), (-70, 0, -10)), armR((4, 28, 0), (-70, 0, 10)), Torso=(2, 0, 0), Head=(8, 0, 0), mouth='')
    P = keys((0, STAND), (.9, PLANT), (2.4, POWER), (3.9, pose(POWER, legs((-38, -36, 0), (58, 21, 0), (-38, 36, 0), (58, -21, 0)), armL((24, -34, 0), (-112, 0, -20)), armR((24, 34, 0), (-112, 0, 20)), Torso=(26, 0, 0), Head=(14, 0, 0))), (4.25, ROAR, 'snap'), (6.6, pose(ROAR, Torso=(-16, 0, 0))), (7.4, pose(POWER, mouth='')))(t)
    j = ramp(t, 1.4, 4.0) * (1 - ramp(t, 6.4, 7.2)); big = ramp(t, 4.2, 4.5)
    P['x'] = P.get('x', 0) + .016 * j * S(73 * t); P['y'] = P.get('y', 0) + .009 * j * S(61 * t)
    P.update(hair(6 + 20 * j + 34 * big * j + 7 * j * S(29 * t), 3 + 14 * j + 30 * big * j + 10 * j * S(29 * t - 1), 2 + 12 * j + 30 * big * j + 12 * j * S(29 * t - 2), 6 * j * S(17 * t)))
    return P

NEW = [('17_sprint', 'Esprint', 1.84, sprint), ('18_ganchos', 'Ganchos', 1.7, hooks), ('19_patada_giratoria', 'Patada giratoria', 1.7, spinkick), ('20_contraataque', 'Contraataque', 2.3, counter),
       ('21_puno_electrico', 'Puño eléctrico', 2.3, epunch), ('22_combate_aereo', 'Combate aéreo', 1.6, aerial_flip), ('23_dash', 'Dash', 1.4, dash), ('24_proyectil', 'Proyectil', 1.5, projectile),
       ('25_rafaga_energia', 'Ráfaga de energía', 2.5, rapid), ('26_rayo_solar', 'Rayo de la Puerta Solar', 5.4, solarbeam), ('27_esfera', 'Esfera concentrada', 3.3, sphere), ('28_barrera', 'Barrera', 2.4, barrier),
       ('29_bombardeo', 'Bombardeo aéreo', 2.4, bombard), ('30_onda_omni', 'Onda omnidireccional', 2.7, omni), ('31_aterrizaje', 'Aterrizaje y recuperación', 2.6, land), ('32_concentracion', 'Concentración total', 7.4, pplus)]
LIBRARY = [(m[0], m[1], m[2], m[3]) for m in MOVES] + NEW
FN = {m[0][3:]: m[3] for m in LIBRARY}
