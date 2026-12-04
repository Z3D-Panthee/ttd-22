# conditioning.py — Conditionnement I0 / I1, V2.2
# Deux horloges : DT_COND = 0.1 s ici, DT_MESURE = 1.0 s ailleurs
# Indexation verrouillée :
# k=0 : T0 = Ta, z0_cond = 0
# à chaque pas k : x_k = T_cible - T_k
#                 z_{k+1} = z_k + x_k * DT_COND
#                 T_{k+1} = T_k + DT_COND * [a*P - kth*(T_k - Ta)]

import config as C
from generator import step

def condition_I0(Ta):
    """
    I0 — Conditionnement ambiant
    P = 0 pendant tout le conditionnement
    Retourne dict avec z0, T0, N_cond, admissible = |z0| < 50
    """
    Delta = abs(C.T_CIBLE - Ta)

    if Delta == 0:
        T_cond = 2.0
    else:
        T_cond = min(2.0, 45.0 / Delta)

    # Plancher 0.5 s
    if T_cond < 0.5:
        T_cond = 0.5

    N_cond = int(round(T_cond / C.DT_COND))

    T = float(Ta)
    z = 0.0

    for _ in range(N_cond):
        x = C.T_CIBLE - T
        z = z + x * C.DT_COND
        # P = 0, sans bruit en conditionnement
        T = step(T=T, P_appliquee=0.0, Ta=Ta, eps_prime=0.0, dt=C.DT_COND)

    z0 = z
    admissible = abs(z0) < 50

    return {
        "z0": z0,
        "T0": T,
        "N_cond": N_cond,
        "T_cond": T_cond,
        "admissible": admissible,
    }

def condition_I1(Ta):
    """
    I1 — Conditionnement préchauffé, 2 phases
    Phase A : P = 60 W jusqu'à T >= 35.0
    Phase B : P = P_hold constant jusqu'à z > 200 ou 60 s total
    Retourne dict avec N_A, z_A, N_B, z0, T_fin, admissible, conforme
    """
    # --- Phase A : Chauffe ---
    T = float(Ta)
    z = 0.0
    N_A = 0

    # Sécurité : max 600 pas = 60 s
    while T < C.T_HOLD and N_A < 600:
        x = C.T_CIBLE - T
        z = z + x * C.DT_COND
        T = step(T=T, P_appliquee=C.P_PRECHAUFFE, Ta=Ta, eps_prime=0.0, dt=C.DT_COND)
        N_A += 1

    z_A = z
    T_A = T

    # --- Phase B : Maintien nominal, puissance constante ---
    P_hold = C.K_TH * (C.T_HOLD - Ta) / C.A
    N_B = 0
    N_total = N_A

    # Tant que z <= 200 et total < 60 s (600 pas)
    while z <= 200.0 and N_total < 600:
        x = C.T_CIBLE - T
        z = z + x * C.DT_COND
        T = step(T=T, P_appliquee=P_hold, Ta=Ta, eps_prime=0.0, dt=C.DT_COND)
        N_B += 1
        N_total += 1

    z0 = z
    T_fin = T

    admissible = z0 > 200
    conforme = abs(T_fin - C.T_HOLD) <= 2.0

    return {
        "z0": z0,
        "T_fin": T_fin,
        "T_A": T_A,
        "z_A": z_A,
        "N_A": N_A,
        "N_B": N_B,
        "N_total": N_total,
        "duree_totale_s": N_total * C.DT_COND,
        "P_hold": P_hold,
        "admissible": admissible,
        "conforme": conforme,
    }