# statistics.py — T3 + Freedman-Lane, V2.2 / v0.6.3
# Base : statistics.py v0.5, corrections listées ci-dessous
# CORRECTIONS v0.6.3 (audit) :
# - UN SEUL contraste T3, utilisé pour observé ET permutés.
#   Avant : compute_T3 = moyennes, freedman_lane = coef*8. Deux définitions, risque de divergence.
#   Après : compute_T3(Y, design, jour) = coef OLS de l'interaction triple * 8, avec effet jour.
#   freedman_lane appelle EXACTEMENT la même fonction pour T3_obs et T3_perm.
# - Effet jour DANS M0 et M1 : dummies jour, sinon l'effet jour contamine T3.
#   Permutation intra-jour + modèle sans jour = incohérent. On met jour dans les deux.
# - Compatibilité : compute_T3(Y_dict) ancien API encore acceptée, mais main.py DOIT
#   utiliser compute_T3(Y, design, jour). L'ancien API est marquée dépréciée.
# - T3 = 8 * coef triple en codage 0/1. On le documente, on ne le change pas.
# - ALPHA = 0.01 ne vit pas ici, il vit dans config.py. On ne le recode pas.

import numpy as np

def _design_matrix(design, jour):
    # design : liste de (C,O,I), jour : liste de jour_idx
    # Colonnes M0 : [1, C, O, I, C*O, C*I, O*I, dummies jour (sans 1er jour)]
    # Colonnes M1 : M0 + [C*O*I]
    # Effet jour dans les deux modèles, pour retirer l'effet jour de T3.
    design = list(design)
    jour = list(jour)
    jours_uniques = sorted(set(jour))
    # Dummies jour : on garde tous sauf le premier pour éviter colinéarité avec intercept
    jour_ref = jours_uniques[0] if jours_uniques else None
    X0 = []
    X1 = []
    for (c, o, i), j in zip(design, jour):
        c = float(c); o = float(o); i = float(i)
        base = [1.0, c, o, i, c*o, c*i, o*i]
        # Dummies jour
        dummies = [1.0 if j == jj else 0.0 for jj in jours_uniques if jj != jour_ref]
        row0 = base + dummies
        row1 = base + [c*o*i] + dummies
        X0.append(row0)
        X1.append(row1)
    return np.array(X0, dtype=float), np.array(X1, dtype=float)

def compute_T3(Y_dict_or_Y, design=None, jour=None):
    # NOUVELLE API v0.6.3 : compute_T3(Y, design, jour)
    #   Y : liste des Y factoriels, design : liste (C,O,I), jour : liste jour_idx
    #   Retourne le contraste T3 = 8 * coef interaction triple, avec effet jour retiré.
    # ANCIENNE API (dépréciée) : compute_T3(Y_dict) avec Y_dict = moyennes par cellule "000".."111"
    #   Gardée pour compatibilité, mais main.py ne doit PLUS l'utiliser.
    if design is None and jour is None and isinstance(Y_dict_or_Y, dict):
        # Ancienne API : moyennes par cellule, sans effet jour
        Y_dict = Y_dict_or_Y
        def get(key):
            if isinstance(key, (list, tuple)):
                key = "".join(str(int(x)) for x in key)
            else:
                key = str(key)
            return float(Y_dict[key])
        return get("111") - get("110") - get("101") - get("011") + get("100") + get("010") + get("001") - get("000")
    # Nouvelle API
    Y = np.asarray(Y_dict_or_Y, dtype=float)
    X0, X1 = _design_matrix(design, jour)
    beta1, *_ = np.linalg.lstsq(X1, Y, rcond=None)
    # En codage 0/1, le contraste T3 = 8 * coef de C*O*I
    # C'est le même estimateur que celui utilisé dans les permutations
    return float(beta1[-1] * 8.0)

def freedman_lane(Y, design, jour, B=10000, seed=20261211):
    # Freedman-Lane harmonisé v0.6.3 :
    # 1. Ajuste M0 (sans COI, AVEC effet jour)
    # 2. Résidus = Y - Y_hat_M0
    # 3. Permutation intra-jour des résidus (préserve l'effet jour)
    # 4. Y^(b) = Y_hat_M0 + e^(b)
    # 5. Ajuste M1 (avec COI, AVEC effet jour), T3^(b) = même contraste que T3_obs
    # 6. p = (1 + #{|T3^(b)| >= |T3_obs|}) / (B+1)
    # Retourne (p, T3_obs, liste_T3_perm) — main.py doit utiliser T3_obs d'ici,
    # ou compute_T3(Y, design, jour) qui donne le même chiffre.
    # Changement v0.6.3 : on retourne aussi T3_obs pour éviter que main.py recalcule
    # T3 avec une autre fonction. Si main.py attend (p, T3_perm), il doit être mis à jour.
    Y = np.array(Y, dtype=float)
    jour_arr = np.array(jour)
    X0, X1 = _design_matrix(design, jour)

    # M0 : moindres carrés
    beta0, *_ = np.linalg.lstsq(X0, Y, rcond=None)
    Y_hat0 = X0 @ beta0
    resid = Y - Y_hat0

    # T3 observé via LA MÊME fonction que les permutations
    T3_obs = compute_T3(Y, design, jour)

    rng