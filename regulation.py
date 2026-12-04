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
    # x_{-1} = x_0 pour PID
    # Boucle 200 pas : consigne -> appliquée -> step -> x, z
    # Retourne (L_reg, trajectoire complète, n_saturations, violations)
