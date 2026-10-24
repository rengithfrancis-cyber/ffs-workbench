"""Stable form of Eqs. 9B.281-9B.289 (corrected kernel) checked against 60-digit evaluation of the printed-structure form."""
import math, mpmath as mp
mp.mp.dps = 60

def stable(g0, g1, q, z):
    d = math.sqrt(1+z); rq = math.sqrt(q); pi = math.pi
    m1 = (-1050*pi*g1 + 105*pi*g0*(3+7*z) - 4*rq*(35 - 70*z + 35*z**2 + 189*d*z**0.5 + 61*d*z**1.5))/(rq*(168+152*z)*z**0.5*d)
    n = 2*(-105*pi*g1 + 45*pi*g0*z + rq*(28 + 24*z - 52*z**2 + 44*d*z**1.5))/(rq*(19*z + 21))   # = M3*eta*(z - 1)
    g2 = rq/(945*pi)*(108 + 180*z + 576*z**2 - 864*z**3 + (1056 + 128*m1)*d*z**2.5 + n*(-171*z**2 - 99*z - 45))
    g3 = rq/(13860*pi)*(880 + 1232*z + 2112*z**2 + 7040*z**3 - 11264*z**4 + (13056 + 1280*m1)*d*z**3.5 + n*(-2057*z**3 - 1353*z**2 - 825*z - 385))
    g4 = rq/(45045*pi)*(1820 + 2340*z + 3328*z**2 + 5824*z**3 + 19968*z**4 - 33280*z**5 + (37376 + 3072*m1)*d*z**4.5
                        + n*(-5681*z**4 - 4017*z**3 - 2769*z**2 - 1729*z - 819))
    return [g2, g3, g4]

def reference(g0, g1, q, z, k42=910):
    g0, g1, q, z = map(mp.mpf, (g0, g1, q, z)); d, w, e, rq, pi = mp.sqrt(1+z), mp.sqrt(1-z), mp.sqrt(1/z-1), mp.sqrt(q), mp.pi
    m1 = (-1050*pi*g1 + 105*pi*g0*(3+7*z) - 4*rq*(35 - 70*z + 35*z**2 + 189*d*z**0.5 + 61*d*z**1.5))/(rq*(168+152*z)*z**0.5*d)
    m3 = 2*(-105*pi*g1 + 45*pi*g0*z + rq*(28 + 24*z - 52*z**2 + 44*d*z**1.5))/(rq*(-21 + 2*z + 19*z**2)*e)
    g2 = rq/(945*pi)*(108+180*z+576*z**2-864*z**3+(1056+128*m1)*d*z**2.5 + m3*(45*e+54*e*z+72*e*z**2-315*w*z**2.5+144*e*z**3))
    g3 = rq/(13860*pi)*(880+1232*z+2112*z**2+7040*z**3-11264*z**4+(13056+1280*m1)*d*z**3.5 + m3*(385*e+440*e*z+528*e*z**2+704*e*z**3-3465*w*z**3.5+1408*e*z**4))
    g4 = rq/(45045*pi)*(1820+2340*z+3328*z**2+5824*z**3+19968*z**4-33280*z**5+(37376+3072*m1)*d*z**4.5 + m3*(819*e+k42*e*z+1040*e*z**2+1248*e*z**3+1664*e*z**4-9009*w*z**4.5+3328*e*z**5))
    return [g2, g3, g4]

worst = 0
for g0, g1, q in [(1.0921, 0.5202, 1.5189), (0.6, 0.12, 1.2), (2.0, 1.6, 3.0), (0.4, 0.08, 1.0)]:
    for deg in [1e-4, 0.01, 0.5, 1, 5, 10, 30, 45, 60, 80, 89, 89.9, 89.99, 89.9999]:
        z = math.sin(math.radians(deg))
        s, r = stable(g0, g1, q, z), reference(g0, g1, q, z)
        worst = max(worst, max(abs(a - float(b)) for a, b in zip(s, r)))
print('max |stable - 60-digit reference| =', worst)
z = 1 - 1e-12
print('G4 near phi = 90 with 909:', mp.nstr(reference(1.0921, 0.5202, 1.5189, z, 909)[2], 8), ' with 910:', mp.nstr(reference(1.0921, 0.5202, 1.5189, z, 910)[2], 8))
