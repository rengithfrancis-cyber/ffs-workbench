"""Review reference: exact power integration of the two adopted weight-function pieces.

Independent of application g2_g4_at_phi and wf_integrate_at_phi. This supports a
numerical review of the recorded engineering adoption, not its qualification.
The 0.1 degree fixture is away from the ill-conditioned deepest endpoint.
"""
import math


def polynomial_k(degrees, a, c, t, stress, a0, a1):
    q = 1 + 1.464 * (a / c) ** 1.65
    phi, beta = math.radians(degrees), degrees / 90
    z = math.sin(phi)
    delta, eta, rq = math.sqrt(1 + z), math.sqrt(1 / z - 1), math.sqrt(q)
    g0 = sum(x * beta ** i for i, x in enumerate(a0))
    g1 = sum(x * beta ** i for i, x in enumerate(a1))
    m1 = (-1050 * math.pi * g1 + 105 * math.pi * g0 * (3 + 7*z)
          - 4*rq*(35 - 70*z + 35*z*z + 189*delta*z**.5 + 61*delta*z**1.5)) / (rq*(168 + 152*z)*math.sqrt(z)*delta)
    m2 = (3 - m1) / 3
    m3 = 2*(-105*math.pi*g1 + 45*math.pi*g0*z + rq*(28 + 24*z - 52*z*z + 44*delta*z**1.5)) / (rq*(-21 + 2*z + 19*z*z)*eta)
    m4 = (1 + m3*eta)*z/(z - 1)
    moments = []
    for n in range(5):
        left = sum(math.comb(n, k)*(-1)**k*(1/(2*k+1) + m1/(2*k+3) + m2/(2*k+5)) for k in range(n+1))
        right = sum(math.comb(n, k)*(eta**(2*k+1)/(2*k+1) + m3*eta**(2*k+2)/(2*k+2) + m4*eta**(2*k+3)/(2*k+3)) for k in range(n+1))
        moments.append(2*math.sqrt(q*z)/math.pi*z**n*(delta*left + math.sqrt(1-z)*right))
    return sum(stress[n]*moments[n]*(a/t)**n for n in range(5))*math.sqrt(math.pi*a/q)
