"""Independent derivation for API 579-1:2021 9B.14.5(c), Eqs. 9B.281-9B.300 (a = 1, z = sin phi).

h1 = delta/sqrt(pi (z - x)) [1 + M1 (1 - x/z) + M2 (1 - x/z)^2]          0 <= x <= z     (9B.298)
h2 = omega/sqrt(pi (x - z)) [1 + M3 (x/z - 1)^(1/2) + M4 (x/z - 1)]       z <= x <= 1     (9B.299)
G_n = sqrt(Q/pi) * int x^n h dx  (K for sigma = (x/a)^n is G_n sqrt(pi a / Q)).
Substituting x = z(1 - u^2) and x = z(1 + v^2) turns both pieces into polynomial integrals:
  int_0^z x^n h1 dx = 2 delta sqrt(z/pi) int_0^1 (z(1-u^2))^n (1 + M1 u^2 + M2 u^4) du
  int_z^1 x^n h2 dx = 2 omega sqrt(z/pi) int_0^eta (z(1+v^2))^n (1 + M3 v + M4 v^2) dv,  eta = sqrt(1/z - 1).
This uses neither the application's code nor Codex's probe."""
import json
import sympy as sp

z, Q, G0, G1, M1, M3 = sp.symbols('z Q G0 G1 M1 M3', positive=True)
u, v = sp.symbols('u v', positive=True)
d, w, e = sp.sqrt(1+z), sp.sqrt(1-z), sp.sqrt(1/z-1)
pi, half, three_half = sp.pi, sp.Rational(1, 2), sp.Rational(3, 2)


def moment(n, m1, m2, m3, m4):
    p1 = sp.integrate(sp.expand((z*(1-u**2))**n*(1 + m1*u**2 + m2*u**4)), (u, 0, 1))
    p2 = sp.integrate(sp.expand((z*(1+v**2))**n*(1 + m3*v + m4*v**2)), (v, 0, e))
    return 2*sp.sqrt(Q*z)/pi*(d*p1 + w*p2)


M1p = (-1050*pi*G1 + 105*pi*G0*(3+7*z) - 4*sp.sqrt(Q)*(35 - 70*z + 35*z**2 + 189*d*z**half + 61*d*z**three_half))/(sp.sqrt(Q)*(168+152*z)*z**half*d)
M3p = 2*(-105*pi*G1 + 45*pi*G0*z + sp.sqrt(Q)*(28 + 24*z - 52*z**2 + 44*d*z**three_half))/(sp.sqrt(Q)*(-21 + 2*z + 19*z**2)*e)
M4f = lambda m3: (1 + m3*e)*z/(z - 1)                                     # 9B.293 as printed


def printed_g(n, m1, m3):
    """G2-G4 as printed (9B.281-9B.289); k42 is the eta*z coefficient of G42."""
    if n == 2:
        g21 = 108 + 180*z + 576*z**2 - 864*z**3 + (1056 + 128*m1)*d*z**sp.Rational(5, 2)
        g22 = m3*(45*e + 54*e*z + 72*e*z**2 - 315*w*z**sp.Rational(5, 2) + 144*e*z**3)
        return sp.sqrt(Q)/(945*pi)*(g21 + g22)
    if n == 3:
        g31 = 880 + 1232*z + 2112*z**2 + 7040*z**3 - 11264*z**4 + (13056 + 1280*m1)*d*z**sp.Rational(7, 2)
        g32 = m3*(385*e + 440*e*z + 528*e*z**2 + 704*e*z**3 - 3465*w*z**sp.Rational(7, 2) + 1408*e*z**4)
        return sp.sqrt(Q)/(13860*pi)*(g31 + g32)
    raise ValueError


def g4(m1, m3, k42):
    g41 = 1820 + 2340*z + 3328*z**2 + 5824*z**3 + 19968*z**4 - 33280*z**5 + (37376 + 3072*m1)*d*z**sp.Rational(9, 2)
    g42 = m3*(819*e + k42*e*z + 1040*e*z**2 + 1248*e*z**3 + 1664*e*z**4 - 9009*w*z**sp.Rational(9, 2) + 3328*e*z**5)
    return sp.sqrt(Q)/(45045*pi)*(g41 + g42)


PTS = [(sp.Rational(1, 7), sp.Rational(109, 100), sp.Rational(52, 100), sp.Rational(1519, 1000)),
       (sp.Rational(7, 10), sp.Rational(2, 1), sp.Rational(4, 10), sp.Rational(3, 1)),
       (sp.Rational(1, 2), sp.Rational(4, 10), sp.Rational(1, 10), sp.Rational(1, 1)),
       (sp.Rational(707107, 1000000), sp.Rational(109211984375, 10**11), sp.Rational(52019171875, 10**11), sp.Rational(1518906341, 10**9))]
num = lambda ex, sub: float(sp.N(ex.subs(sub), 40))
out = {}
for label, m2f in (('printed M2 = (M1 - 3)/3', lambda m1: (m1-3)/3), ('reversed M2 = (3 - M1)/3', lambda m1: (3-m1)/3)):
    eqs = [moment(0, M1, m2f(M1), M3, M4f(M3)) - G0, moment(1, M1, m2f(M1), M3, M4f(M3)) - G1]
    sol = sp.solve(eqs, [M1, M3], dict=True)[0]
    rows = []
    for zz, g0, g1, q in PTS:
        sub = {z: zz, G0: g0, G1: g1, Q: q}
        m1, m3 = sol[M1].subs(sub), sol[M3].subs(sub)
        row = {'z': float(zz), 'M1_solved_minus_9B.290': num(sol[M1] - M1p, sub), 'M3_solved_minus_9B.292': num(sol[M3] - M3p, sub)}
        # with the printed M1/M3, the moments of the weight function vs printed G2-G4
        m1p, m3p = M1p.subs(sub), M3p.subs(sub)
        for n in (0, 1, 2, 3, 4):
            mom = moment(n, m1p, m2f(m1p), m3p, M4f(m3p)).subs(sub)
            if n < 2:
                row[f'moment{n}/G{n}'] = float(sp.N(mom/(g0 if n == 0 else g1), 30))
            elif n < 4:
                row[f'moment{n} - printed G{n}'] = float(sp.N(mom - printed_g(n, m1p, m3p).subs(sub), 30))
            else:
                row['moment4 - printed G4 (909)'] = float(sp.N(mom - g4(m1p, m3p, 909).subs(sub), 30))
                row['moment4 - G4 with 910'] = float(sp.N(mom - g4(m1p, m3p, 910).subs(sub), 30))
        rows.append(row)
    out[label] = rows
print(json.dumps(out, indent=1))
