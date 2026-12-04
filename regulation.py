# regulation.py - V2.2
import config as C
from generator import step

P_MAX = {0: 100.0, 1: 50.0}
K_P = C.K_P
K_I = C.K_I
K_D = C.K_D
K_T = C.K_T
Z_REF = 200.0

def clip_appliquee(P_consigne, kappa):
    return min(max(P_consigne, 0.0), P_MAX[kappa])

def controller_P(x, z, kappa, x_prev): return K_P*x
def controller_PI(x, z, kappa, x_prev): return K_P*x + K_I*z
def controller_PID(x, z, kappa, x_prev): return K_P*x + K_I*z + K_D*(x-x_prev)
def controller_TTD(x, z, kappa, x_prev):
    # P_consigne = Kp*x + Ki*z + KT*kappa*x*(z/200)
    # PAS de clip ici, le clip est dans clip_appliquee
    return K_P*x + K_I*z + K_T*kappa*x*(z/Z_REF)

def run_closed_loop(controller_fn, T0, z0, Ta, eps_sequence, kappa):
    # x = T_CIBLE - T  (meme definition que x_from_T dans generator.py)
    # x_{-1} = x_0 pour PID
    # Boucle 200 pas : consigne -> appliquee -> step -> x, z
    # Retourne (L_reg, trajectoire complete, n_saturations, violations)
    T = T0
    z = z0
    x_prev = C.T_CIBLE - T0
    trajectoire = []
    n_saturations = 0
    violations = 0
    L_reg = 0.0

    for k in range(200):
        x = C.T_CIBLE - T
        # 1. Consigne du controleur
        P_consigne = controller_fn(x, z, kappa, x_prev)
        # 2. Clip applique
        P_appliquee = clip_appliquee(P_consigne, kappa)
        if P_appliquee != P_consigne:
            n_saturations += 1
        # 3. Bruit
        eps_prime = eps_sequence[k] if k < len(eps_sequence) else 0.0
        # 4. Step physique
        T_new = step(T=T, P_appliquee=P_appliquee, Ta=Ta, eps_prime=eps_prime, dt=1.0)
        # 5. Mise a jour integrale z (somme des x)
        z = z + x
        trajectoire.append((T_new, P_appliquee, x, z))
        # 6. Critere L_reg = somme x^2
        L_reg += x * x
        if abs(x) > 10.0:
            violations += 1
        x_prev = x
        T = T_new

    return (L_reg, trajectoire, n_saturations, violations)