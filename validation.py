# validation.py — Plis + J_CV, V2.2
# Plis au niveau trajectoire, jamais d'observations d'une même trajectoire
# réparties entre train et test.
import numpy as np

def make_folds(n_traj, K=5, seed=20261206):
    rng = np.random.default_rng(seed)
    idx = np.arange(n_traj)
    rng.shuffle(idx)
    folds = []
    # Répartition équilibrée
    splits = np.array_split(idx, K)
    for k in range(K):
        test_idx = splits[k]
        train_idx = np.concatenate([splits[j] for j in range(K) if j != k])
        folds.append((train_idx.tolist(), test_idx.tolist()))
    return folds

def compute_J_CV(models, D_ident, folds):
    # models = {"TTD": model_ttd_global, "flex": model_flex_global} — ignoré, on refit par pli
    # On refait le fit sur chaque pli train pour éviter la fuite.
    from identification import (
        fit_F2_TTD, fit_flexible,
        predict_F2_TTD, predict_flexible,
        build_X_TTD, build_X_flex, rows_from_trajs,
    )

    mse_ttd_all = []
    mse_flex_all = []
    mae_ttd_all = []
    mae_flex_all = []

    for (train_idx, test_idx) in folds:
        train_trajs = [D_ident[i] for i in train_idx]
        test_trajs = [D_ident[i] for i in test_idx]

        # Construction X, y depuis les trajectoires
        train_rows = rows_from_trajs(train_trajs)
        test_rows = rows_from_trajs(test_trajs)

        X_ttd, y_ttd = build_X_TTD(train_rows)
        X_flex, y_flex = build_X_flex(train_rows)

        # Fit avec la bonne signature X, y
        m_ttd = fit_F2_TTD(X_ttd, y_ttd)
        m_flex = fit_flexible(X_flex, y_flex)

        # Prédictions sur test
        for r in test_rows:
            y_true = r["x_next"]
            y_ttd_pred = predict_F2_TTD(m_ttd, r["x"], r["P_appliquee"], r["kappa"], r["z_norm"])
            y_flex_pred = predict_flexible(m_flex, r)
            mse_ttd_all.append((y_true - y_ttd_pred) ** 2)
            mse_flex_all.append((y_true - y_flex_pred) ** 2)
            mae_ttd_all.append(abs(y_true - y_ttd_pred))
            mae_flex_all.append(abs(y_true - y_flex_pred))

    J_ttd = float(np.mean(mse_ttd_all)) if mse_ttd_all else float("inf")
    J_flex = float(np.mean(mse_flex_all)) if mse_flex_all else float("inf")

    # Pour main.py, on retourne seulement les 2 MSE
    # Le détail MAE / biais est calculé dans le CSV si besoin
    return J_ttd, J_flex