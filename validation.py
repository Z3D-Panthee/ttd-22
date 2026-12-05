# validation.py — Plis + J_CV, V2.2 / v0.6.3
# Base : validation.py v0.5, corrections listées ci-dessous
# CORRECTIONS v0.6.3 (audit) :
# - Plis au niveau TRAJECTOIRE, jamais d'observations d'une même trajectoire
#   réparties entre train et test. C'est ce qui évite la fuite temporelle.
# - Re-fit COMPLET par pli : fit sur train uniquement, test sur test uniquement.
#   Les modèles passés en argument sont IGNORÉS volontairement.
#   Si on les utilisait, les observations de test auraient participé à l'entraînement.
# - API unifiée : predict(model, X) avec X = build_X(rows). Plus de predict(model, x, P, ...)
#   C'est la même API que main.py utilise. Sinon les deux modules divergent.
# - Retour enrichi : J par pli + résidus OOS par trajectoire, pour que main.py
#   n'ait pas à refaire sa propre boucle CV. Une seule implémentation.
# - Normalisation (si elle existe dans identification.py) doit être fittée sur train
#   uniquement, via build_X / fit. On ne normalise JAMAIS sur tout D_ident avant les plis.

import numpy as np

def make_folds(n_traj, K=5, seed=20261206):
    # Plis au niveau trajectoire, mélange avec graine fixe pour reproductibilité
    # Chaque trajectoire apparaît dans exactement UN pli test
    rng = np.random.default_rng(seed)
    idx = np.arange(n_traj)
    rng.shuffle(idx)
    folds = []
    splits = np.array_split(idx, K)
    for k in range(K):
        test_idx = splits[k]
        train_idx = np.concatenate([splits[j] for j in range(K) if j != k])
        folds.append((train_idx.tolist(), test_idx.tolist()))
    return folds

def compute_J_CV(models, D_ident, folds):
    """CV sans fuite.
    models : IGNORÉ volontairement (modèles globaux). On refit par pli.
    Retourne (J_ttd, J_flex) pour compatibilité, + détails via compute_J_CV_detail.
    main.py DOIT utiliser compute_J_CV_detail pour les résidus OOS, pas refaire sa boucle."""
    detail = compute_J_CV_detail(models, D_ident, folds)
    return detail["J_ttd"], detail["J_flex"]

def compute_J_CV_detail(models, D_ident, folds):
    """Version complète v0.6.3.
    Retourne J global, J par pli, MAE, résidus OOS par trajectoire.
    Résidus OOS : par trajectoire, jamais mélangés entre trajectoires."""
    from identification import (
        fit_F2_TTD, fit_flexible,
        predict_F2_TTD, predict_flexible,
        build_X_TTD, build_X_flex, rows_from_trajs,
    )
    # models ignoré : on refit par pli pour éviter la fuite
    _ = models

    J_ttd_par_pli = []
    J_flex_par_pli = []
    mae_ttd_all = []
    mae_flex_all = []
    oos_resid_ttd = []  # [{"traj_idx":..., "fold":..., "resid": [...]}, ...]
    oos_resid_flex = []

    for fold_idx, (train_idx, test_idx) in enumerate(folds):
        train_trajs = [D_ident[i] for i in train_idx]
        test_trajs = [D_ident[i] for i in test_idx]

        # Fit sur TRAIN uniquement
        train_rows = rows_from_trajs(train_trajs)
        X_ttd_tr, y_ttd_tr = build_X_TTD(train_rows)
        X_flex_tr, y_flex_tr = build_X_flex(train_rows)
        m_ttd = fit_F2_TTD(X_ttd_tr, y_ttd_tr)
        m_flex = fit_flexible(X_flex_tr, y_flex_tr)

        # Prédictions sur TEST via API unifiée predict(model, X)
        # On calcule J par pli sur l'ensemble du pli test
        test_rows = rows_from_trajs(test_trajs)
        X_ttd_te, y_ttd_te = build_X_TTD(test_rows)
        X_flex_te, y_flex_te = build_X_flex(test_rows)
        y_pred_ttd = np.asarray(predict_F2_TTD(m_ttd, X_ttd_te), dtype=float)
        y_pred_flex = np.asarray(predict_flexible(m_flex, X_flex_te), dtype=float)
        y_ttd_te = np.asarray(y_ttd_te, dtype=float)
        y_flex_te = np.asarray(y_flex_te, dtype=float)

        mse_ttd_fold = float(np.mean((y_ttd_te - y_pred_ttd) ** 2))
        mse_flex_fold = float(np.mean((y_flex_te - y_pred_flex) ** 2))
        J_ttd_par_pli.append(mse_ttd_fold)
        J_flex_par_pli.append(mse_flex_fold)
        mae_ttd_all.extend(np.abs(y_ttd_te - y_pred_ttd).tolist())
        mae_flex_all.extend(np.abs(y_flex_te - y_pred_flex).tolist())

        # Résidus OOS PAR TRAJECTOIRE, pour l'analyse d'autocorrélation
        # On recalcule par trajectoire test individuellement, jamais en mélangeant
        for ti, traj_obj in enumerate(test_trajs):
            rows_one = rows_from_trajs([traj_obj])
            X1_ttd, y1_ttd = build_X_TTD(rows_one)
            X1_flex, y1_flex = build_X_flex(rows_one)
            if len(y1_ttd) > 1:
                p1 = np.asarray(predict_F2_TTD(m_ttd, X1_ttd), dtype=float)
                r1 = (np.asarray(y1_ttd, dtype=float) - p1).tolist()
                oos_resid_ttd.append({"traj_idx": int(test_idx[ti]), "fold": fold_idx, "resid": r1})
            if len(y1_flex) > 1:
                p1f = np.asarray(predict_flexible(m_flex, X1_flex), dtype=float)
                r1f = (np.asarray(y1_flex, dtype=float) - p1f).tolist()
                oos_resid_flex.append({"traj_idx": int(test_idx[ti]), "fold": fold_idx, "resid": r1f})

    J_ttd = float(np.mean(J_ttd_par_pli)) if J_ttd_par_pli else float("inf")
    J_flex = float(np.mean(J_flex_par_pli)) if J_flex_par_pli else float("inf")
    return {
        "J_ttd": J_ttd,
        "J_flex": J_flex,
        "J_ttd_par_pli": J_ttd_par_pli,
        "J_flex_par_pli": J_flex_par_pli,
        "MAE_ttd": float(np.mean(mae_ttd_all)) if mae_ttd_all else None,
        "MAE_flex": float(np.mean(mae_flex_all)) if mae_flex_all else None,
        "oos_resid_ttd": oos_resid_ttd,
        "oos_resid_flex": oos_resid_flex,
        "note": "CV sans fuite : re-fit par pli, plis au niveau trajectoire, modèles globaux ignorés",
    }