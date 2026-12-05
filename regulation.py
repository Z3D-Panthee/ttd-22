# regulation.py — Contrôleurs + boucle fermée, V2.2 / v0.6.1
# Base : regulation.py v0.5 + corrections v0.6 + audit v0.6.1
# CORRECTIONS v0.6.1 (audit) :
# A. Pénalité : 50 -> 1000. Borne théorique L_reg réussite = 635.
#    1000 > 635, donc un échec ne peut JAMAIS battre une réussite.
#    + classement lexicographique : réussie > échouée, toujours.
# B. Vérification de l'état FINAL T après la boucle (avant : oublié).
# C. Pénalité définie UNE SEULE FOIS dans config.py, importée ici. Plus de 2 sources.
# D. P_moy = vraie moyenne arithmétique, P_RMS = racine moyenne carrée. Les deux.
# E. eps_sequence doit faire EXACTEMENT 200, sinon RuntimeError (plus de 0 silencieux).
# F. duree_saturation = n_saturations * DT_MESURE (en secondes, pas en pas).

import config as C
from generator import step, step_with_interaction, x_from_T, z_update

# Pénalité importée de config.py — SEULE source de vérité (Correction C)
# config.py v0.6.1 : PENALITE_ECHEC_FIXE = 1000.0
# Justification : borne théorique L_reg réussite = 625 + 10 = 635, 1000 > 635
PENALITE_ECHEC_FIXE = C.PENALITE_ECHEC_FIXE
T_MIN_ADMISSIBLE = 15.0
T_MAX_ADMISSIBLE = 60.0
N_PAS = 200

def clip_appliquee(P_consigne, kappa):
    return float(min(max(P_consigne, 0.0), C.P_MAX[kappa]))

def controller_P(x, z, kappa, x_prev):
    return C.K_P * x

def controller_PI(x, z, kappa, x_prev):
    return C.K_P * x + C.K_I * z

def controller_PID(x, z, kappa, x_prev):
    return C.K_P * x + C.K_I * z + C.K_D * (x - x_prev)

def controller_TTD(x, z, kappa, x_prev):
    # PI + interaction triadique
    return C.K_P * x + C.K_I * z + C.K_T * kappa * x * (z / C.Z_REF)

def controller_TTD_ablated(x, z, kappa, x_prev):
    # ABLATION v0.6 : TTD sans terme d'interaction = PI
    return C.K_P * x + C.K_I * z

def run_closed_loop(controller_fn, T0, z0, Ta, eps_sequence, kappa):
    # Correction E : exiger exactement 200 perturbations
    if len(eps_sequence) != N_PAS:
        raise RuntimeError(f"eps_sequence doit faire exactement {N_PAS}, reçu {len(eps_sequence)}. Exécution interrompue.")
    T = float(T0)
    z = float(z0)
    x = x_from_T(T)
    x_prev = x
    traj = []
    sum_x2 = 0.0
    sum_P2 = 0.0
    sum_P = 0.0
    n_saturations = 0
    n_violations = 0
    n_hors_intervalle = 0
    for t in range(N_PAS):
        x = x_from_T(T)
        P_cons = float(controller_fn(x, z, kappa, x_prev))
        P_app = clip_appliquee(P_cons, kappa)
        # Saturation = consigne hors bornes (événement de commande)
        if P_cons != P_app:
            n_saturations += 1
        # Violation = puissance appliquée hors bornes (ne devrait jamais arriver, clip)
        if P_app > C.P_MAX[kappa] + 0.01 or P_app < -0.01:
            n_violations += 1
        if T < T_MIN_ADMISSIBLE or T > T_MAX_ADMISSIBLE:
            n_hors_intervalle += 1
        sum_x2 += x * x
        sum_P2 += P_app * P_app
        sum_P += P_app
        eps = float(eps_sequence[t])
        z_norm = z / C.Z_REF
        T_next = step_with_interaction(T, P_app, Ta, eps, z_norm, dt=C.DT_MESURE)
        traj.append({"t": t, "T": T, "x": x, "z": z, "z_norm": z_norm, "P_consigne": P_cons, "P_appliquee": P_app, "kappa": kappa})
        x_prev = x
        z = z_update(z, x, C.DT_MESURE)
        T = T_next
    # Correction B : vérifier l'état FINAL après la boucle
    if T < T_MIN_ADMISSIBLE or T > T_MAX_ADMISSIBLE:
        n_hors_intervalle += 1
    T_len = N_PAS
    comp_erreur = (1.0 / T_len) * sum_x2
    comp_energie = 0.001 * (1.0 / T_len) * sum_P2
    L_reg_brut = comp_erreur + comp_energie
    echec = n_hors_intervalle > 0
    if echec:
        L_reg_brut = float("inf")
        L_reg_penalise = float(PENALITE_ECHEC_FIXE)
    else:
        L_reg_penalise = float(L_reg_brut)
    # Correction F : durée en secondes
    duree_saturation = float(n_saturations * C.DT_MESURE)
    return {
        "L_reg": float(L_reg_brut),
        "L_reg_penalise": float(L_reg_penalise),
        "L_reg_succes": float(L_reg_brut) if not echec else None,
        "echec": bool(echec),
        "comp_erreur": float(comp_erreur),
        "comp_energie": float(comp_energie),
        "traj": traj,
        "n_saturations": n_saturations,
        "duree_saturation": duree_saturation,
        "n_violations": n_violations,
        "n_hors_intervalle": n_hors_intervalle,
        "P_moy": float(sum_P / T_len),  # Correction D : vraie moyenne arithmétique
        "P_RMS": float(sum_P2 / T_len) ** 0.5,  # Correction D : racine moyenne carrée
        "T_final": float(T),  # NOUVEAU : pour audit état final
    }

def run_paired(controller_fn_a, controller_fn_b, T0, z0, Ta, eps_sequence, kappa):
    """Comparaison APPARIÉE v0.6.
    Mêmes T0, z0, Ta, eps_sequence, kappa pour les deux.
    Classement lexicographique : réussie > échouée, toujours."""
    res_a = run_closed_loop(controller_fn_a, T0, z0, Ta, eps_sequence, kappa)
    res_b = run_closed_loop(controller_fn_b, T0, z0, Ta, eps_sequence, kappa)
    diff = float(res_b["L_reg_penalise"] - res_a["L_reg_penalise"])
    # Classement lexicographique : on ne compare L_reg que si même statut échec
    # Si statuts différents, le non-échec gagne, quel que soit L_reg_penalise
    if res_a["echec"] != res_b["echec"]:
        a_gagne = bool(not res_a["echec"] and res_b["echec"])
    else:
        a_gagne = bool(res_a["L_reg_penalise"] < res_b["L_reg_penalise"])
    return {
        "res_a": res_a,
        "res_b": res_b,
        "diff_penalise": diff,
        "a_gagne": a_gagne,
        "egalite": bool(res_a["L_reg_penalise"] == res_b["L_reg_penalise"] and res_a["echec"] == res_b["echec"]),
        "conditions": {"T0": float(T0), "z0": float(z0), "Ta": float(Ta), "kappa": int(kappa)},
    }