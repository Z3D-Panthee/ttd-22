# identification.py — Fit F2 TTD + flexible, V2.2 / v0.6.3
# Base : identification.py v0.5, corrections listées ci-dessous
# CORRECTIONS v0.6.3 (audit) :
# - API UNIFIÉE : predict(model, X) avec X = build_X(rows). Plus de predict(model, x, P, ...)
#   C'est la seule API que validation.py et main.py utilisent.
#   Les anciennes signatures scalaires sont gardées en _predict_one, dépréciées.
# - Construction X flexible IDENTIQUE dans build_X_flex et dans predict.
#   Avant : build_X_flex et predict_flexible construisaient v séparément, risque de divergence.
#   Après : une seule fonction _v_flex(row) utilisée des deux côtés.
# - Normalisation flexible : mu / sigma UNIQUEMENT sur train, jamais sur test.
#   C'est déjà le cas, on le verrouille : predict ne recalcule jamais mu/sigma.
# - SANS fuite : aucune innovation dans les entrées. X_train, y_train sont déjà construits.
# - TTD : X = [1, x, P, kappa, P*z_norm], y = x_next. 5 coef, OLS.
#   Flexible : v = 9 features, ridge lambda=config, normalisation train uniquement.

import numpy as np
import config as C

# ---------- Construction des vecteurs ----------

def build_X_TTD(rows):
    # rows : liste de dicts {x, P_appliquee, kappa, z_norm, x_next}
    # X = [1, x_t, P_t, kappa, P_t*z_norm], y = x_{t+1}
    # P_t*z_norm = interaction GÉNÉRATEUR dans X, c'est la feature que le modèle apprend.
    # Ne pas confondre avec K_T*kappa*x*z_norm du CONTRÔLEUR (regulation.py).
    X = []
    y = []
    for r in rows:
        X.append([1.0, r["x"], r["P_appliquee"], float(r["kappa"]), r["P_appliquee"] * r["z_norm"]])
        y.append(r["x_next"])
    return np.array(X, dtype=float), np.array(y, dtype=float)

def _v_flex(r):
    # UNE SEULE construction de v, utilisée par build_X_flex ET predict_flexible.
    # v = [x, z, kappa, P, x-x_prev, P*z_norm, x^2, z^2, x*z]
    # x_prev stocké dans la row si disponible, sinon x (dérivée = 0)
    x_prev = r.get("x_prev", r["x"])
    return [
        r["x"], r["z"], float(r["kappa"]), r["P_appliquee"],
        r["x"] - x_prev, r["P_appliquee"] * r["z_norm"],
        r["x"] ** 2, r["z"] ** 2, r["x"] * r["z"],
    ]

def build_X_flex(rows):
    X = []
    y = []
    for r in rows:
        X.append(_v_flex(r))
        y.append(r["x_next"])
    return np.array(X, dtype=float), np.array(y, dtype=float)

def rows_from_trajs(trajs):
    # trajs : liste de dicts D_ident avec "traj" ou liste de rows
    rows = []
    for obj in trajs:
        if isinstance(obj, dict) and "traj" in obj:
            traj_rows = obj["traj"]
            for i, r in enumerate(traj_rows):
                r2 = dict(r)
                if i == 0:
                    r2["x_prev"] = r["x"]
                else:
                    r2["x_prev"] = traj_rows[i-1]["x"]
                rows.append(r2)
        elif isinstance(obj, dict) and "x" in obj:
            rows.append(obj)
        elif isinstance(obj, list):
            rows.extend(obj)
    return rows

# ---------- Fit ----------

def fit_F2_TTD(X_train, y_train):
    # X = [1, x_t, P_t, kappa, P_t*z_norm], y = x_{t+1}
    # Moindres carrés ordinaires, retourne c0..c4
    X = np.array(X_train, dtype=float)
    y = np.array(y_train, dtype=float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    return {"coef": coef, "type": "TTD"}

def fit_flexible(X_train, y_train):
    # Normalisation : moyenne / écart-type calculés UNIQUEMENT sur train
    # Ridge lambda=config, pas de pénalité sur le biais
    # Ne jamais normaliser avec test
    X = np.array(X_train, dtype=float)
    y = np.array(y_train, dtype=float)
    mu = X.mean(axis=0)
    sigma = X.std(axis=0)
    sigma[sigma == 0] = 1.0
    Xn = (X - mu) / sigma
    Xn_b = np.column_stack([np.ones(len(Xn)), Xn])
    A = Xn_b.T @ Xn_b + C.LAMBDA_RIDGE * np.eye(Xn_b.shape[1])
    A[0, 0] -= C.LAMBDA_RIDGE
    coef = np.linalg.solve(A, Xn_b.T @ y)
    return {"coef": coef, "mu": mu, "sigma": sigma, "type": "flex"}

# ---------- Predict — API UNIFIÉE v0.6.3 ----------

def predict_F2_TTD(model, X):
    # NOUVELLE API : predict(model, X) avec X = build_X_TTD(rows)
    # X : (n, 5) ou (5,) — retourne array (n,) ou float si 1D
    # ANCIENNE API predict(model, x, P, kappa, z_norm) : DÉPRÉCIÉE, voir _predict_F2_TTD_one
    coef = np.asarray(model["coef"], dtype=float)
    X_arr = np.asarray(X, dtype=float)
    if X_arr.ndim == 1:
        return float(X_arr @ coef)
    return X_arr @ coef

def predict_flexible(model, X):
    # NOUVELLE API : predict(model, X) avec X = build_X_flex(rows)
    # X : (n, 9) ou (9,) — retourne array (n,) ou float si 1D
    # Normalisation avec mu/sigma du TRAIN stockés dans le modèle, jamais recalculés.
    # ANCIENNE API predict(model, dict_row) : DÉPRÉCIÉE, voir _predict_flexible_one
    coef = np.asarray(model["coef"], dtype=float)
    mu = np.asarray(model["mu"], dtype=float)
    sigma = np.asarray(model["sigma"], dtype=float)
    X_arr = np.asarray(X, dtype=float)
    if X_arr.ndim == 1:
        vn = (X_arr - mu) / sigma
        vn_b = np.concatenate([[1.0], vn])
        return float(vn_b @ coef)
    Xn = (X_arr - mu) / sigma
    Xn_b = np.column_stack([np.ones(len(Xn)), Xn])
    return Xn_b @ coef

# ---------- Compatibilité dépréciée ----------

def _predict_F2_TTD_one(model, x, P, kappa, z_norm):
    # Ancienne signature scalaire, gardée pour tests, ne pas utiliser dans validation/main
    coef = model["coef"]
    v = np.array([1.0, x, P, float(kappa), P * z_norm])
    return float(v @ coef)

def _predict_flexible_one(model, row):
    # Ancienne signature dict, gardée pour tests, ne pas utiliser dans validation/main
    v = np.array(_v_flex(row), dtype=float)
    return predict_flexible(model, v)