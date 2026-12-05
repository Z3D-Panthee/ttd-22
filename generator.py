# generator.py — Générateur thermique V2.2 / v0.6.3
# Base : generator.py v0.5, physique INCHANGÉE
# CORRECTIONS v0.6.3 (audit) :
# - Documentation verrouillée : interaction GÉNÉRATEUR != interaction CONTRÔLEUR
# - x = T_CIBLE - T : x > 0 quand T < cible, donc z accumule le déficit thermique
# - z = accumulation de l'erreur thermique, PAS "usure physique"
# - kappa n'apparaît PAS dans le générateur. Le générateur ne connaît pas kappa.
#   C'est le contrôleur TTD qui utilise kappa. Ne pas mélanger.
# - TTD corrobore avec tout SI et SEULEMENT SI les 4 tests tiennent :
#   prédiction (J_CV) + statistique (T3) + régulation (L_reg apparié) + ablation (gain apparié)
#   Si un seul casse, pas d'EUREKA.

import config as C

A = C.A
K_TH = C.K_TH
BETA = C.BETA
T_CIBLE = C.T_CIBLE

def step(T, P_appliquee, Ta, eps_prime, dt=1.0):
    # Générateur A (sans interaction) : référence, pour comparaison
    # T_{t+1} = T + dt*[a*P - kth*(T-Ta) + eps']
    return T + dt * (A * P_appliquee - K_TH * (T - Ta) + eps_prime)

def step_with_interaction(T, P_appliquee, Ta, eps_prime, z_norm, dt=1.0):
    # Générateur B (avec interaction) : celui qu'on utilise dans D_ident et D_reg
    # T_{t+1} = T + dt*[a*P - kth*(T-Ta) + eps' + BETA*P*z_norm]
    # Interaction GÉNÉRATEUR : BETA * P * z_norm
    #   BETA = 0.0005 (config.py)
    #   P = puissance appliquée en W
    #   z_norm = z / Z_REF, z = accumulation erreur thermique
    # C'est le MONDE simulé : quand z est grand, la même puissance chauffe un peu plus.
    # ---
    # NE PAS CONFONDRE avec l'interaction CONTRÔLEUR TTD (regulation.py) :
    #   K_T * kappa * x * z_norm
    #   K_T = 0.5, kappa = état de configuration, x = T_CIBLE - T
    # C'est la DÉCISION : quand kappa=1 et x,z grands, le contrôleur pousse plus.
    # Le contrôleur ne connaît PAS BETA. Il ne connaît que K_T, kappa, x, z.
    # Si on confondait les deux, le test serait circulaire.
    return T + dt * (A * P_appliquee - K_TH * (T - Ta) + eps_prime + BETA * P_appliquee * z_norm)

def x_from_T(T):
    # Erreur thermique signée : x = T_CIBLE - T
    # x > 0 : T en dessous de la cible (il faut chauffer)
    # x < 0 : T au-dessus de la cible
    # x = 0 : T exactement à la cible
    return T_CIBLE - T

def z_update(z, x, dt):
    # z = accumulation de l'erreur thermique : z_{t+1} = z_t + x*dt
    # z grand = on est resté longtemps en dessous de la cible
    # Ce n'est PAS une "usure physique", c'est une mémoire de l'erreur
    return z + x * dt