# statistics.py — V2.2 / v0.6.3
# Freedman-Lane : T3_obs et permutations = même contraste, même effet jour
# v0.6.3 : freedman_lane retourne (p, T3_obs, T3_perm) pour éviter que main.py dépaquette mal

import numpy as np

def _design_matrix(design, jour):
    """Matrice réduite : intercept + effet jour + effets principaux + interactions doubles.
    SANS interaction triple. C'est le modèle H0 pour Freedman-Lane."""
    design = list(design)
    jour = list(jour)
    n = len(design)
    jours_uniques = sorted(set(jour))
    # Colonnes : 1, jour dummies (sans 1er), C, O, I, C*O, C*I, O*I
    cols = []
    cols.append(np.ones(n))
    for j in jours_uniques[1:]:
        cols.append(np.array([1.0 if jj == j else 0.0 for jj in jour]))
    C = np.array([d[0] for d in design], dtype=float)
    O = np.array([d[1] for d in design], dtype=float)
    I = np.array([d[2] for d in design], dtype=float)
    cols.extend([C, O, I, C*O, C*I, O*I])
    return np.column_stack(cols)

def compute_T3(Y, design, jour):
    """T3 harmonisé v0.6.3.
    1. Retire l'effet jour (moyenne par jour)
    2. Contraste triple sur les moyennes par cellule : (C*O*I)
    Même fonction pour observé et permuté."""
    Y = np.asarray(Y, dtype=float)
    design = list(design)
    jour = list(jour)
    # 1. Retrait effet jour
    Y_adj = Y.copy()
    for j in sorted(set(jour)):
        mask = np.array([jj == j for jj in jour])
        Y_adj[mask] = Y[mask] - np.mean(Y[mask])
    # 2. Moyennes par cellule (C,O,I)
    means = {}
    for idx, d in enumerate(design):
        key = (int(d[0]), int(d[1]), int(d[2]))
        means.setdefault(key, []).append(Y_adj[idx])
    for k in means:
        means[k] = float(np.mean(means[k]))
    # Si une cellule manque, on ne peut pas calculer T3
    for c in [0, 1]:
        for o in [0, 1]:
            for i in [0, 1]:
                if (c, o, i) not in means:
                    raise ValueError(f"Cellule manquante pour T3 : {(c, o, i)}")
    # Contraste triple : + - - + - + + - (ordre 000,001,010,011,100,101,110,111)
    T3 = (
        + means[(1, 1, 1)]
        - means[(1, 1, 0)]
        - means[(1, 0, 1)]
        + means[(1, 0, 0)]
        - means[(0, 1, 1)]
        + means[(0, 1, 0)]
        + means[(0, 0, 1)]
        - means[(0, 0, 0)]
    )
    return float(T3)

def freedman_lane(Y, design, jour, B=10000, seed=20261211):
    """Freedman-Lane v0.6.3.
    Retourne (p_value, T3_obs, T3_perm) — 3 valeurs, pas 2.
    T3_obs calculé avec compute_T3, T3_perm avec la même compute_T3."""
    Y = np.asarray(Y, dtype=float)
    design = list(design)
    jour = list(jour)
    # v0.6.3 : rng défini AVANT utilisation — c'était le bug
    rng = np.random.default_rng(seed)
    # T3 observé, même fonction que les permutations
    T3_obs = compute_T3(Y, design, jour)
    # Modèle réduit H0
    X_red = _design_matrix(design, jour)
    beta_hat, *_ = np.linalg.lstsq(X_red, Y, rcond=None)
    y_hat = X_red @ beta_hat
    resid = Y - y_hat
    T3_perm = []
    for _ in range(int(B)):
        # Permutation des résidus, Y* = y_hat + resid permuté
        resid_perm = rng.permutation(resid)
        Y_star = y_hat + resid_perm
        T3_perm.append(compute_T3(Y_star, design, jour))
    T3_perm = np.array(T3_perm, dtype=float)
    # p = (1 + nb perm >= obs) / (B + 1)
    p_value = float((1.0 + np.sum(T3_perm >= T3_obs)) / (len(T3_perm) + 1.0))
    return p_value, float(T3_obs), T3_perm