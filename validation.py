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

def _extract_xy(D_ident, indices):
    # Retourne X_TTD, X_flex, y pour les trajectoires données
    # On laisse identification.py construire les vecteurs, ici on retourne les trajs
    return [D_ident[i] for i in indices]

def compute_J_CV(models, D_ident, folds):
    # models = {"TTD": model_ttd_global, "flex": model_flex_global}
    # On refait le fit sur chaque pli train pour éviter la fuite.
    from identification import fit_F2_TTD, fit_flexible, predict_F2_TTD, predict_flexible

    mse_ttd_all = []
    mse_flex_all = []
    mae_ttd_all = []
    mae_flex_all = []

    for (train_idx, test_idx) in folds:
        train_trajs = [D_ident[i] for i in train_idx]
        test_trajs = [D_ident[i] for i in test_idx]

        m_ttd = fit_F2_TTD(train_trajs)
        m_flex = fit_flexible(train_trajs)

        # Prédictions sur test
        for traj in test_trajs:
            for row in traj["traj"]:
                y_true = row["x_next"]
                y_ttd = predict_F2_TTD(m_ttd, row["x"], row["P_appliquee"], row["kappa"], row["z_norm"])
                y_flex = predict_flexible(m_flex, row)
                mse_ttd_all.append((y_true - y_ttd) ** 2)
                mse_flex_all.append((y_true - y_flex) ** 2)
                mae_ttd_all.append(abs(y_true - y_ttd))
                mae_flex_all.append(abs(y_true - y_flex))

    J_ttd = float(np.mean(mse_ttd_all)) if mse_ttd_all else float("inf")
    J_flex = float(np.mean(mse_flex_all)) if mse_flex_all else float("inf")

    # Pour main.py, on retourne seulement les 2 MSE
    # Le détail MAE / biais est calculé dans le CSV si besoin
    return J_ttd, J_flex