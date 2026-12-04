# statistics.py — T3 + Freedman-Lane, V2.2
import numpy as np

def compute_T3(Y_dict):
    # Y_dict : moyennes par cellule 000..111
    # T3 = Y111 - Y110 - Y101 - Y011 + Y100 + Y010 + Y001 - Y000
    def get(key):
        # Accepte "111" ou (1,1,1) ou 111
        if isinstance(key, (list, tuple)):
            key = "".join(str(int(x)) for x in key)
        else:
            key = str(key)
        return float(Y_dict[key])
    return get("111") - get("110") - get("101") - get("011") + get("100") + get("010") + get("001") - get("000")

def _design_matrix(design):
    # design : liste de (C,O,I)
    # Colonnes : [1, C, O, I, C*O, C*I, O*I, jour?]
    # Pour M0 : sans interaction triple. Pour M1 : avec.
    # Ici on construit M0 et M1 sans effet jour (jour géré par permutation intra-jour)
    X0 = []
    X1 = []
    for (c, o, i) in design:
        X0.append([1.0, float(c), float(o), float(i), float(c*o), float(c*i), float(o*i)])
        X1.append([1.0, float(c), float(o), float(i), float(c*o), float(c*i), float(o*i), float(c*o*i)])
    return np.array(X0), np.array(X1)

def freedman_lane(Y, design, jour, B=5000, seed=20261204):
    # 1. Ajuste M0 (sans COI)
    # 2. Résidus, permutation intra-jour
    # 3. Y^(b) = Y_hat_M0 + e^(b)
    # 4. Ajuste M1, calcule T3^(b)
    # 5. p = (1 + #{|T3^(b)|>=|T3_obs|}) / (B+1)
    # Retourne (p, liste_T3_perm) pour compatibilité avec main.py
    Y = np.array(Y, dtype=float)
    jour = np.array(jour)
    X0, X1 = _design_matrix(design)

    # M0 : moindres carrés
    beta0, *_ = np.linalg.lstsq(X0, Y, rcond=None)
    Y_hat0 = X0 @ beta0
    resid = Y - Y_hat0

    # T3 observé via M1
    beta1, *_ = np.linalg.lstsq(X1, Y, rcond=None)
    # Contraste T3 = 8 * coef interaction triple (car codage 0/1)
    # On calcule directement via moyennes pour être exact
    # Mais pour les permutations, on utilise le coef * 8
    T3_obs = float(beta1[-1] * 8.0)

    # Alternative exacte par moyennes si design complet et équilibré :
    # On garde le coef, c'est l'estimateur OLS du contraste.
    rng = np.random.default_rng(seed)
    count = 0
    T3_perm_list = []

    # Indices par jour
    jours_uniques = np.unique(jour)
    idx_par_jour = {j: np.where(jour == j)[0] for j in jours_uniques}

    for b in range(B):
        e_perm = resid.copy()
        for j in jours_uniques:
            idx = idx_par_jour[j]
            e_perm[idx] = rng.permutation(resid[idx])
        Y_b = Y_hat0 + e_perm
        beta1_b, *_ = np.linalg.lstsq(X1, Y_b, rcond=None)
        T3_b = float(beta1_b[-1] * 8.0)
        T3_perm_list.append(T3_b)
        if abs(T3_b) >= abs(T3_obs):
            count += 1

    p = (1.0 + count) / (B + 1.0)
    return float(p), T3_perm_list