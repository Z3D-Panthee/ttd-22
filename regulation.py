# regulation.py — Contrôleurs + boucle fermée, V2.2
import config as C
from generator import step, step_with_interaction, x_from_T, z_update

def clip_appliquee(P_consigne, kappa):
    return float(min(max(P_consigne, 0.0), C.P_MAX[kappa]))

def controller_P(x, z, kappa, x_prev):
    return C.K_P * x

def controller_PI(x, z, kappa, x_prev):
    return C.K_P * x + C.K_I * z

def controller_PID(x, z, kappa, x_prev):
    return C.K_P * x + C.K_I * z + C.K_D * (x - x_prev)

def controller_TTD(x, z, kappa, x_prev):
    return C.K_P * x + C.K_I * z + C.K_T * kappa * x * (z / C.Z_REF)

def run_closed_loop(controller_fn, T0, z0, Ta, eps_sequence, kappa):
    T = float(T0)
    z = float(z0)
    x = x_from_T(T)
    x_prev = x
    traj = []
    sum_x2 = 0.0
    sum_P2 = 0.0
    n_saturations = 0
    n_violations = 0
    n_hors_intervalle = 0
    duree_saturation = 0
    for t in range(200):
        x = x_from_T(T)
        P_cons = float(controller_fn(x, z, kappa, x_prev))
        P_app = clip_appliquee(P_cons, kappa)
        if P_cons != P_app:
            n_saturations += 1
            duree_saturation += 1
        if P_app > C.P_MAX[kappa] + 0.01:
            n_violations += 1
        if T < 15.0 or T > 60.0:
            n_hors_intervalle += 1
        sum_x2 += x * x
        sum_P2 += P_app * P_app
        eps = float(eps_sequence[t]) if t < len(eps_sequence) else 0.0
        z_norm = z / C.Z_REF
        T_next = step_with_interaction(T, P_app, Ta, eps, z_norm, dt=C.DT_MESURE)
        traj.append({"t": t, "T": T, "x": x, "z": z, "z_norm": z_norm, "P_consigne": P_cons, "P_appliquee": P_app, "kappa": kappa})
        x_prev = x
        z = z_update(z, x, C.DT_MESURE)
        T = T_next
    T_len = 200
    L_reg = (1.0 / T_len) * sum_x2 + 0.001 * (1.0 / T_len) * sum_P2
    if n_hors_intervalle > 0:
        L_reg = float("inf")
    return {"L_reg": float(L_reg), "traj": traj, "n_saturations": n_saturations, "duree_saturation": duree_saturation, "n_violations": n_violations, "n_hors_intervalle": n_hors_intervalle, "P_moy": float(sum_P2 / T_len) ** 0.5 if T_len else 0.0}