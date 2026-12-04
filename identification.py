# identification.py — Fit F2 TTD + flexible, V2.2
# SANS fuite : aucune innovation eps / eps_prime dans les entrées.
# X_train, y_train sont déjà construits par validation.py / main.py
# Normalisation flexible : UNIQUEMENT sur train, jamais sur test.

import numpy as np
import config as C

# ---------- Construction des vecteurs ----------

def build_X_TTD(rows):
    # rows : liste de dicts {x, P_appliquee, kappa, z_norm, x_next}
    # X = [1, x_t, P_t, kappa, P_t*z_norm], y = x_{t+1}
    X = []
    y = []
    for r in rows:
        X.append([1.0, r["x"], r["P_appliquee"], float(r["kappa"]), r["P_appliquee"] * r["z_norm"]])
        y.append(r["x_next"])
    return np.array(X, dtype=float), np.array(y, dtype=float)

def build_X_flex(rows):
    # v_t = [x, z, kappa, P, x-x_prev, P*z_norm] + [x^2, z^2, x*z]
    # x_prev est stocké dans la row si disponible, sinon on utilise x (dérivée = 0)
    X = []
    y = []
    for r in rows:
        x_prev = r.get("x_prev", r["x"])
        v = [
            r["x"], r["z"], float(r["kappa"]), r["P_appliquee"],
            r["x"] - x_prev, r["P_appliquee"] * r["z_norm"],
            r["x"] ** 2, r["z"] ** 2, r["x"] * r["z"],
        ]
        X.append(v)
        y.append(r["x_next"])
    return np.array(X, dtype=float), np.array(y, dtype=float)

def rows_from_trajs(trajs):
    # trajs : liste de dicts D_ident avec "traj" ou liste de rows
    rows = []
    for obj in trajs:
        if isinstance(obj, dict) and "traj" in obj:
            # On ajoute x_prev pour le terme dérivé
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
    # v_t = [x, z, kappa, P, x-x_prev, P*z_norm] + [x^2, z^2, x*z]
    # Normalisation : moyenne / écart-type calculés UNIQUEMENT sur train
    # Ridge lambda=1.0, retourne (coef, scaler)
    # Ne jamais normaliser avec test
    X = np.array(X_train, dtype=float)
    y = np.array(y_train, dtype=float)
    mu = X.mean(axis=0)
    sigma = X.std(axis=0)
    sigma[sigma == 0] = 1.0
    Xn = (X - mu) / sigma
    # Biais + Ridge, pas de pénalité sur le biais
    Xn_b = np.column_stack([np.ones(len(Xn)), Xn])
    A = Xn_b.T @ Xn_b + C.LAMBDA_RIDGE * np.eye(Xn_b.shape[1])
    A[0, 0] -= C.LAMBDA_RIDGE
    coef = np.linalg.solve(A, Xn_b.T @ y)
    return {"coef": coef, "mu": mu, "sigma": sigma, "type": "flex"}

# ---------- Predict ----------

def predict_F2_TTD(model, x, P, kappa, z_norm):
    coef = model["coef"]
    v = np.array([1.0, x, P, float(kappa), P * z_norm])
    return float(v @ coef)

def predict_flexible(model, row_or_v):
    # Accepte soit un dict row, soit un vecteur v déjà construit
    if isinstance(row_or_v, dict):
        r = row_or_v
        x_prev = r.get("x_prev", r["x"])
        v = np.array([
            r["x"], r["z"], float(r["kappa"]), r["P_appliquee"],
            r["x"] - x_prev, r["P_appliquee"] * r["z_norm"],
            r["x"] ** 2, r["z"] ** 2, r["x"] * r["z"],
        ], dtype=float)
    else:
        v = np.array(row_or_v, dtype=float)
    vn = (v - model["mu"]) / model["sigma"]
    vn_b = np.concatenate([[1.0], vn])
    return float(vn_b @ model["coef"])