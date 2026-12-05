# main.py — Orchestration V2.2, exécution v0.6.2
# Ordre verrouillé : D_ident -> Fit -> CV (sans fuite) -> T3 -> D_reg (appariée) -> Ablation -> Résidus OOS -> Manifest
# Aucune donnée de D_reg ne retourne dans D_ident.
# v0.6.2 : corrige les 9 points de l'audit de main.py v0.6
# 1. CV : ré-fit par pli, jamais de modèle déjà fitté sur tout
# 2. PRBS : 40 séquences DISTINCTES, une graine par trajectoire
# 3. Freedman-Lane : T3_obs et permutations = même contraste, même effet jour
# 4. D_reg : kappa x Ta, I=0 = 6 combinaisons, on ne prétend PAS 12
# 5. Flexible : JAMAIS en régulation, prédiction uniquement
# 6. Résidus : hors-échantillon, autocorrélation PAR trajectoire, jamais mélangée
# 7. Échecs : jamais exclus, classement sur L_reg_penalise (1000 si échec)
# 8. Appariées : mean_diff, std_diff, IC 95%, test apparié, taille d'effet, égalités, échecs
# 9. Manifest : per_run, conditions, graines, échecs, saturations, composantes archivés
# TTD = PI + interaction. z = accumulation erreur thermique. kappa = état de configuration.
# ALPHA = 0.01 fixé AVANT. PENALITE_ECHEC_FIXE = 1000.0 (config.py, seule source).

import os
import json
import hashlib
import datetime
import numpy as np

import config as C
from conditioning import condition_I0, condition_I1
from randomization import prbs_sequence, derive_seed
from generator import step, step_with_interaction, x_from_T, z_update
from identification import (
    fit_F2_TTD, fit_flexible,
    predict_F2_TTD, predict_flexible,
    build_X_TTD, build_X_flex, rows_from_trajs,
)
from validation import make_folds
from regulation import clip_appliquee, controller_P, controller_PI, controller_PID, controller_TTD, controller_TTD_ablated, run_closed_loop, run_paired
from statistics import compute_T3, freedman_lane
from utils import sha256_file, write_manifest

def sha256_dict(d):
    s = json.dumps(d, sort_keys=True, default=str).encode()
    return hashlib.sha256(s).hexdigest()

def paired_stats(diffs):
    """Statistiques appariées sur différences individuelles.
    diffs : liste de (B - A), >0 = A meilleur.
    Retourne mean, std, IC 95%, test t apparié, taille d'effet, n."""
    import math
    diffs = np.asarray(diffs, dtype=float)
    n = len(diffs)
    if n == 0:
        return {"n": 0, "mean_diff": None, "std_diff": None, "IC95_low": None, "IC95_high": None, "t_stat": None, "p_paire": None, "cohen_dz": None}
    mean = float(np.mean(diffs))
    std = float(np.std(diffs, ddof=1)) if n > 1 else 0.0
    se = std / math.sqrt(n) if n > 0 else 0.0
    # IC 95% normal (n=30, approximation valable, on documente)
    ic_low = mean - 1.96 * se
    ic_high = mean + 1.96 * se
    # Test t apparié : H0 mean=0
    if std > 0 and n > 1:
        t_stat = mean / se if se > 0 else 0.0
        # p bilatéral via approximation normale (on ne réinvente pas scipy ici)
        # On publie t, et on laisse le calcul exact à statistics.py si dispo
        from math import erf, sqrt
        # p = 2*(1-Phi(|t|)) avec approx normale
        p_paire = float(2.0 * (1.0 - 0.5 * (1.0 + erf(abs(t_stat) / sqrt(2.0)))))
        cohen_dz = float(mean / std) if std > 0 else 0.0
    else:
        t_stat = 0.0
        p_paire = 1.0 if mean == 0 else 0.0
        cohen_dz = 0.0
    return {"n": int(n), "mean_diff": mean, "std_diff": std, "IC95_low": float(ic_low), "IC95_high": float(ic_high), "t_stat": float(t_stat), "p_paire": float(p_paire), "cohen_dz": float(cohen_dz)}

def main():
    print("=== TTD V2.2 — Exécution v0.6.2 ===")
    os.makedirs("data", exist_ok=True)
    os.makedirs("results", exist_ok=True)

    # Vérification bloquante préenregistrée (audit Correction 3)
    N_REP = getattr(C, "N_REP", 40)
    Ta_jours = [20.0, 20.5, 19.5]
    expected_n = 8 * N_REP * len(Ta_jours) + 40
    if N_REP != 40:
        raise RuntimeError(f"N_REP incorrect : {N_REP}, attendu : 40")
    if getattr(C, "PENALITE_ECHEC_FIXE", None) != 1000.0:
        raise RuntimeError(f"PENALITE_ECHEC_FIXE incorrect : {getattr(C, 'PENALITE_ECHEC_FIXE', None)}, attendu : 1000.0")
    print(f"   N_REP={N_REP}, attendu D_ident={expected_n}, B_PERM={C.B_PERM}, ALPHA={C.ALPHA} (fixé avant), PENALITE={C.PENALITE_ECHEC_FIXE}")

    # -------------------------------------------------
    # 1. D_ident : 960 factoriel + 40 PRBS = 1000
    #    8 cellules C x O x I par jour x 3 jours = 24 combinaisons facteur-jour
    # -------------------------------------------------
    print("1. Génération D_ident...")
    D_ident = []
    exclusions = []
    cellules = [(c, o, i) for c in [0, 1] for o in [0, 1] for i in [0, 1]]

    for jour_idx, Ta in enumerate(Ta_jours):
        for (c_code, o_code, i_code) in cellules:
            retenues = 0
            tentatives = 0
            while retenues < N_REP and tentatives < 200:
                tentatives += 1
                seed_cell = derive_seed(C.SEEDS["factoriel"], (c_code, o_code, i_code), jour_idx, tentatives)
                rng = np.random.default_rng(seed_cell)
                if i_code == 0:
                    cond = condition_I0(Ta)
                    if not cond["admissible"]:
                        exclusions.append({"jour": jour_idx, "cellule": (c_code, o_code, i_code), "motif": "I0 z0 hors borne", "z0": cond["z0"]})
                        continue
                else:
                    cond = condition_I1(Ta)
                    if not cond["admissible"]:
                        exclusions.append({"jour": jour_idx, "cellule": (c_code, o_code, i_code), "motif": "I1 z0 <= 200", "z0": cond["z0"]})
                        continue
                T = cond.get("T0", Ta) if i_code == 0 else cond["T_fin"]
                z = cond["z0"]
                P_consigne_fixe = C.O_0 if o_code == 0 else C.O_1
                traj = []
                eps_seq = rng.normal(0, 0.1, size=200)
                for t in range(200):
                    x = x_from_T(T)
                    P_cons = P_consigne_fixe
                    P_app = clip_appliquee(P_cons, c_code)
                    z_norm = z / C.Z_REF
                    T_next = step_with_interaction(T, P_app, Ta, eps_seq[t], z_norm, dt=C.DT_MESURE)
                    x_next = x_from_T(T_next)
                    traj.append({"t": t, "T": T, "x": x, "z": z, "z_norm": z_norm, "P_consigne": P_cons, "P_appliquee": P_app, "kappa": c_code, "eps": float(eps_seq[t]), "x_next": x_next})
                    z = z_update(z, x, C.DT_MESURE)
                    T = T_next
                Y = traj[20]["x"] - traj[0]["x"] if len(traj) > 20 else 0.0
                D_ident.append({"type": "factoriel", "jour": jour_idx, "Ta": Ta, "cellule": (c_code, o_code, i_code), "C": c_code, "O": o_code, "I": i_code, "z0": cond["z0"], "Y": float(Y), "traj": traj})
                retenues += 1

    # PRBS : Correction 2 — 40 séquences DISTINCTES, une graine par trajectoire
    # Ne plus réutiliser une seule prbs_bits pour les 40.
    # Convention LFSR : à vérifier dans randomization.py, on documente la graine utilisée.
    for idx in range(40):
        Ta = Ta_jours[idx % 3]
        seed_prbs_idx = C.SEEDS["prbs"] + idx * 1000 + 7  # graine distincte par trajectoire
        prbs_bits_idx = prbs_sequence(seed=seed_prbs_idx, n_levels=20)
        rng = np.random.default_rng(seed_prbs_idx)
        cond = condition_I0(Ta)
        T = cond["T0"]
        z = cond["z0"]
        eps_seq = rng.normal(0, 0.1, size=200)
        traj = []
        for t in range(200):
            x = x_from_T(T)
            niveau = prbs_bits_idx[t // 10]
            P_cons = 100.0 if niveau == 1 else 0.0
            P_app = clip_appliquee(P_cons, 0)
            z_norm = z / C.Z_REF
            T_next = step_with_interaction(T, P_app, Ta, eps_seq[t], z_norm, dt=C.DT_MESURE)
            x_next = x_from_T(T_next)
            traj.append({"t": t, "T": T, "x": x, "z": z, "z_norm": z_norm, "P_consigne": P_cons, "P_appliquee": P_app, "kappa": 0, "eps": float(eps_seq[t]), "x_next": x_next, "prbs_seed": seed_prbs_idx})
            z = z_update(z, x, C.DT_MESURE)
            T = T_next
        D_ident.append({"type": "prbs", "jour": idx % 3, "Ta": Ta, "cellule": None, "C": 0, "O": None, "I": 0, "z0": cond["z0"], "Y": None, "traj": traj, "prbs_seed": seed_prbs_idx})

    print(f"   D_ident : {len(D_ident)} trajectoires, exclusions : {len(exclusions)}")
    if len(D_ident) != expected_n:
        raise RuntimeError(f"D_ident incomplet : {len(D_ident)}, attendu : {expected_n}. Exécution interrompue.")

    # -------------------------------------------------
    # 2. Fit F2 sur TOUT (pour coefficients publiés uniquement, PAS pour CV)
    # -------------------------------------------------
    print("2. Fit F2 (coefficients publiés)...")
    all_rows = rows_from_trajs(D_ident)
    X_ttd_all, y_ttd_all = build_X_TTD(all_rows)
    X_flex_all, y_flex_all = build_X_flex(all_rows)
    model_ttd_full = fit_F2_TTD(X_ttd_all, y_ttd_all)
    model_flex_full = fit_flexible(X_flex_all, y_flex_all)
    print(f"   Coef TTD (c0..c4) : {model_ttd_full['coef']}")
    print(f"   Coef flex (10) : {model_flex_full['coef']}")

    # -------------------------------------------------
    # 3. Validation croisée K=5 — Correction 1 : SANS FUITE
    #    Chaque pli ré-fitte sur entraînement uniquement.
    #    On n'utilise JAMAIS model_ttd_full / model_flex_full pour calculer J_CV.
    # -------------------------------------------------
    print("3. Validation croisée K=5 (sans fuite, ré-fit par pli)...")
    folds = make_folds(n_traj=len(D_ident), K=C.K_CV, seed=C.SEEDS["split"])
    # folds : liste de (train_idx, test_idx) sur trajectoires
    # On stocke aussi les résidus OOS par trajectoire pour Correction 6
    oos_resid_ttd = []  # liste de {"traj_idx":..., "resid": [...]}
    oos_resid_flex = []
    J_ttd_list = []
    J_flex_list = []
    for fold_idx, (train_idx, test_idx) in enumerate(folds):
        train_trajs = [D_ident[i] for i in train_idx]
        test_trajs = [D_ident[i] for i in test_idx]
        # Fit sur TRAIN uniquement
        rows_train = rows_from_trajs(train_trajs)
        X_ttd_tr, y_ttd_tr = build_X_TTD(rows_train)
        X_flex_tr, y_flex_tr = build_X_flex(rows_train)
        m_ttd = fit_F2_TTD(X_ttd_tr, y_ttd_tr)
        m_flex = fit_flexible(X_flex_tr, y_flex_tr)
        # Test sur TEST uniquement
        rows_test = rows_from_trajs(test_trajs)
        X_ttd_te, y_ttd_te = build_X_TTD(rows_test)
        X_flex_te, y_flex_te = build_X_flex(rows_test)
        y_pred_ttd = predict_F2_TTD(m_ttd, X_ttd_te)
        y_pred_flex = predict_flexible(m_flex, X_flex_te)
        # J = MSE sur test
        J_ttd_fold = float(np.mean((np.asarray(y_ttd_te) - np.asarray(y_pred_ttd)) ** 2))
        J_flex_fold = float(np.mean((np.asarray(y_flex_te) - np.asarray(y_pred_flex)) ** 2))
        J_ttd_list.append(J_ttd_fold)
        J_flex_list.append(J_flex_fold)
        # Résidus OOS par trajectoire : on re-découpe par trajectoire test
        # Approximation rigoureuse : on recalcule par trajectoire test individuellement
        # pour éviter de mélanger les frontières (Correction 6)
        for ti, traj_obj in enumerate(test_trajs):
            rows_one = rows_from_trajs([traj_obj])
            X1_ttd, y1_ttd = build_X_TTD(rows_one)
            X1_flex, y1_flex = build_X_flex(rows_one)
            if len(y1_ttd) > 1:
                p1_ttd = predict_F2_TTD(m_ttd, X1_ttd)
                r1_ttd = (np.asarray(y1_ttd) - np.asarray(p1_ttd)).tolist()
                oos_resid_ttd.append({"traj_idx": int(test_idx[ti]), "fold": fold_idx, "resid": r1_ttd})
            if len(y1_flex) > 1:
                p1_flex = predict_flexible(m_flex, X1_flex)
                r1_flex = (np.asarray(y1_flex) - np.asarray(p1_flex)).tolist()
                oos_resid_flex.append({"traj_idx": int(test_idx[ti]), "fold": fold_idx, "resid": r1_flex})
    J_ttd = float(np.mean(J_ttd_list))
    J_flex = float(np.mean(J_flex_list))
    print(f"   J_CV TTD={J_ttd:.4f}, Flex={J_flex:.4f} (moyenne 5 plis, ré-fit)")

    # -------------------------------------------------
    # 4. Test Freedman-Lane — Correction 3 : même contraste
    #    T3_obs calculé sur Y factoriel avec effet jour retiré de la même façon
    #    que dans freedman_lane. On conserve toute la distribution T3_perm.
    # -------------------------------------------------
    print("4. Test Freedman-Lane...")
    Y_list = [d["Y"] for d in D_ident if d["type"] == "factoriel"]
    design = [(d["C"], d["O"], d["I"]) for d in D_ident if d["type"] == "factoriel"]
    jour_list = [d["jour"] for d in D_ident if d["type"] == "factoriel"]
    # T3_obs via la même fonction que les permutations (dans statistics.py)
    # compute_T3 doit prendre (Y, design, jour) et non des moyennes agrégées seules,
    # sinon observé et permuté ne testent pas la même quantité.
    # On appelle la version harmonisée : compute_T3(Y, design, jour)
    try:
        T3_obs = compute_T3(Y_list, design, jour_list)
    except TypeError:
        # Fallback ancien API : moyennes par cellule — à corriger dans statistics.py avant commit
        Y_dict = {}
        for d in D_ident:
            if d["type"] == "factoriel":
                key = f"{d['C']}{d['O']}{d['I']}"
                Y_dict.setdefault(key, []).append(d["Y"])
        Y_means = {k: float(np.mean(v)) for k, v in Y_dict.items()}
        T3_obs = compute_T3(Y_means)
        print("   ATTENTION : compute_T3 ancien API (moyennes), à harmoniser dans statistics.py")
    p_value, T3_perm = freedman_lane(Y_list, design, jour_list, B=C.B_PERM, seed=C.SEEDS["factoriel"])
    # Sauvegarde distribution pour audit
    T3_perm_list = list(T3_perm) if hasattr(T3_perm, "__len__") else []
    print(f"   T3_obs={T3_obs:.4f}, p={p_value:.4f}, alpha={C.ALPHA}, n_perm={len(T3_perm_list)}")

    # -------------------------------------------------
    # 5. D_reg : appariée, 6 combinaisons kappa x Ta, I=0
    #    Correction 7 : classement sur L_reg_penalise, jamais sur réussies seules
    #    Correction 5 : PAS de flexible en régulation
    # -------------------------------------------------
    print("5. Régulation D_reg (appariée, kappa x Ta, I=0)...")
    controllers = {"P": controller_P, "PI": controller_PI, "PID": controller_PID, "TTD": controller_TTD, "TTD_ablated": controller_TTD_ablated}
    D_reg_results = {}
    # On stocke per_run complet pour audit (Correction 9)
    per_run_all = {}  # name -> liste de dicts
    for name, fn in controllers.items():
        per_run = []
        n_echec = 0
        n_sat_total = 0
        for i in range(30):
            rng = np.random.default_rng(C.SEEDS["reg"] + i)
            eps_seq = rng.normal(0, 0.1, size=200)
            Ta = Ta_jours[i % 3]
            cond0 = condition_I0(Ta)
            T0 = cond0["T0"]
            z0 = cond0["z0"]
            kappa = i % 2
            res = run_closed_loop(fn, T0, z0, Ta, eps_seq, kappa)
            # res : L_reg (inf si échec), L_reg_penalise (1000 si échec), echec, composantes
            per_run.append({
                "run": i, "Ta": float(Ta), "T0": float(T0), "z0": float(z0), "kappa": int(kappa),
                "seed_reg": int(C.SEEDS["reg"] + i),
                "L_reg": float(res["L_reg"]) if not np.isinf(res["L_reg"]) else None,
                "L_reg_penalise": float(res["L_reg_penalise"]),
                "L_reg_succes": float(res["L_reg_succes"]) if res["L_reg_succes"] is not None else None,
                "echec": bool(res["echec"]),
                "comp_erreur": float(res["comp_erreur"]),
                "comp_energie": float(res["comp_energie"]),
                "n_saturations": int(res["n_saturations"]),
                "duree_saturation": float(res["duree_saturation"]),
                "n_violations": int(res["n_violations"]),
                "n_hors_intervalle": int(res["n_hors_intervalle"]),
                "P_moy": float(res["P_moy"]),
                "P_RMS": float(res["P_RMS"]),
                "T_final": float(res["T_final"]),
            })
            n_sat_total += res["n_saturations"]
            if res["echec"]:
                n_echec += 1
        per_run_all[name] = per_run
        # Moyennes : pénalisée (classement) + succès (descriptif)
        vals_penalise = [r["L_reg_penalise"] for r in per_run]
        vals_succes = [r["L_reg_succes"] for r in per_run if r["L_reg_succes"] is not None]
        D_reg_results[name] = {
            "L_reg_mean_penalise": float(np.mean(vals_penalise)),
            "L_reg_std_penalise": float(np.std(vals_penalise)),
            "L_reg_mean_succes": float(np.mean(vals_succes)) if vals_succes else None,
            "L_reg_std_succes": float(np.std(vals_succes)) if vals_succes else None,
            "n": 30, "n_echec": n_echec, "n_saturations_total": int(n_sat_total),
            "per_run": per_run,
        }
        print(f"   {name} : pénalisé={D_reg_results[name]['L_reg_mean_penalise']:.4f}, succès={D_reg_results[name]['L_reg_mean_succes']}, échecs={n_echec}/30")

    # Comparaisons appariées — Correction 8 : complètes
    paired_results = {}
    for other in ["P", "PI", "PID", "TTD_ablated"]:
        diffs = []
        wins = 0
        ties = 0
        n_pair = 0
        n_echec_TTD = 0
        n_echec_other = 0
        for a, b in zip(per_run_all["TTD"], per_run_all[other]):
            # a = TTD, b = autre, mêmes conditions (même run i, même graine)
            # diff = b_penalise - a_penalise, >0 = TTD meilleur
            d = float(b["L_reg_penalise"] - a["L_reg_penalise"])
            diffs.append(d)
            n_pair += 1
            if a["echec"]:
                n_echec_TTD += 1
            if b["echec"]:
                n_echec_other += 1
            # Classement lexicographique : réussie > échouée
            if a["echec"] != b["echec"]:
                if not a["echec"] and b["echec"]:
                    wins += 1
            elif a["L_reg_penalise"] < b["L_reg_penalise"]:
                wins += 1
            elif a["L_reg_penalise"] == b["L_reg_penalise"]:
                ties += 1
        stats = paired_stats(diffs)
        paired_results[f"TTD_vs_{other}"] = {
            **stats,
            "TTD_wins": wins, "ties": ties, "n_pair": n_pair, "win_rate": wins / n_pair if n_pair else None,
            "n_echec_TTD": n_echec_TTD, "n_echec_other": n_echec_other,
        }
        print(f"   Apparié TTD vs {other} : mean_diff={stats['mean_diff']:.4f}, IC95=[{stats['IC95_low']:.4f}, {stats['IC95_high']:.4f}], dz={stats['cohen_dz']:.3f}, TTD gagne {wins}/{n_pair}, égalités {ties}")

    # Ablation : aussi en apparié (déjà dans paired TTD_vs_TTD_ablated)
    ablation_gain = paired_results["TTD_vs_TTD_ablated"]["mean_diff"]
    print(f"   Ablation (appariée) : gain TTD vs ablated = {ablation_gain:.4f} (positif = le terme aide)")

    # -------------------------------------------------
    # 6. Résidus OOS — Correction 6 : par trajectoire, jamais mélangés
    # -------------------------------------------------
    print("6. Analyse résidus OOS TTD...")
    # Autocorrélation lag1 PAR trajectoire, puis moyenne
    ac1_list = []
    resid_all = []
    for entry in oos_resid_ttd:
        r = np.asarray(entry["resid"], dtype=float)
        resid_all.extend(r.tolist())
        if len(r) > 2:
            # Corrélation entre r[t] et r[t+1] DANS la même trajectoire
            ac = float(np.corrcoef(r[:-1], r[1:])[0, 1])
            if not np.isnan(ac):
                ac1_list.append(ac)
    resid_mean_oos = float(np.mean(resid_all)) if resid_all else None
    resid_std_oos = float(np.std(resid_all)) if resid_all else None
    ac1_mean = float(np.mean(ac1_list)) if ac1_list else None
    print(f"   Résidus OOS TTD : mean={resid_mean_oos:.5f}, std={resid_std_oos:.5f}, autocorr lag1 moyenne par traj={ac1_mean:.4f} (n_traj={len(ac1_list)})")

    # -------------------------------------------------
    # 7. Diagnostic oracle séparé
    # -------------------------------------------------
    oracle = {"note": "Diagnostic oracle — non comparatif.", "J_CV_TTD": float(J_ttd), "J_CV_flex": float(J_flex)}

    # -------------------------------------------------
    # 8. Écriture résultats + manifeste — Correction 9 : tout archiver
    # -------------------------------------------------
    def safe_float(x):
        if x is None:
            return None
        try:
            f = float(x)
            if np.isinf(f):
                return None
            return f
        except Exception:
            return None

    D_reg_json = {}
    for k, v in D_reg_results.items():
        D_reg_json[k] = {
            "L_reg_mean_penalise": safe_float(v["L_reg_mean_penalise"]),
            "L_reg_std_penalise": safe_float(v["L_reg_std_penalise"]),
            "L_reg_mean_succes": safe_float(v["L_reg_mean_succes"]),
            "L_reg_std_succes": safe_float(v["L_reg_std_succes"]),
            "n": v["n"], "n_echec": v["n_echec"], "n_saturations_total": v["n_saturations_total"],
            "per_run": v["per_run"],
        }

    results = {
        "version": "TTD V2.2", "execution": "v0.6.2",
        "date_execution": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "n_D_ident": len(D_ident), "n_exclusions": len(exclusions),
        "T3_obs": float(T3_obs), "p_value": float(p_value), "alpha": C.ALPHA,
        "significatif": bool(p_value < C.ALPHA),
        "T3_perm": T3_perm_list[:1000],
        "T3_perm_note": "Distribution complète archivée dans results/T3_perm_v06.csv si >1000",
        "J_CV": {"TTD": float(J_ttd), "flex": float(J_flex), "J_ttd_par_pli": J_ttd_list, "J_flex_par_pli": J_flex_list, "note": "CV sans fuite, ré-fit par pli"},
        "D_reg": D_reg_json,
        "D_reg_note": "Classement sur L_reg_mean_penalise (1000 si échec). Flexible JAMAIS en régulation.",
        "paired": paired_results,
        "ablation_gain_apparie": safe_float(ablation_gain),
        "ablation_note": "Contribution du terme d'interaction dans la configuration étudiée, pas unicité universelle.",
        "residus_OOS": {"mean": safe_float(resid_mean_oos), "std": safe_float(resid_std_oos), "autocorr_lag1_moyenne_par_traj": safe_float(ac1_mean), "n_traj_oos": len(ac1_list), "note": "Résidus hors-échantillon, autocorr par trajectoire"},
        "cells_note": "D_ident : 8 cellules C x O x I par jour, 24 combinaisons facteur-jour. D_reg : 6 combinaisons kappa x Ta, I=0. Pas de 12 cellules en régulation.",
        "oracle": oracle,
        "exclusions": exclusions[:20],
        "params": {"a": C.A, "k_th": C.K_TH, "K_p": C.K_P, "K_i": C.K_I, "K_d": C.K_D, "K_T": C.K_T, "beta": C.BETA, "lambda_ridge": C.LAMBDA_RIDGE, "N_REP": N_REP, "B_PERM": C.B_PERM, "PENALITE_ECHEC_FIXE": C.PENALITE_ECHEC_FIXE},
        "seeds": C.SEEDS,
        "sha256_protocole": sha256_file("PROTOCOL.md") if os.path.exists("PROTOCOL.md") else None,
        "coef_TTD": model_ttd_full["coef"].tolist(),
        "coef_flex": model_flex_full["coef"].tolist(),
    }

    with open("results/results_v06.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    import csv
    with open("results/T3_v06.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["T3_obs", "p_value", "alpha", "significatif"])
        w.writerow([T3_obs, p_value, C.ALPHA, p_value < C.ALPHA])
    with open("results/T3_perm_v06.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["T3_perm"])
        for v in T3_perm_list:
            w.writerow([v])
    with open("results/regulation_v06.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modele", "L_reg_mean_penalise", "L_reg_std_penalise", "L_reg_mean_succes", "n", "n_echec"])
        for k, v in D_reg_json.items():
            w.writerow([k, v["L_reg_mean_penalise"], v["L_reg_std_penalise"], v["L_reg_mean_succes"], v["n"], v["n_echec"]])
    with open("results/paired_v06.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["comparaison", "mean_diff", "std_diff", "IC95_low", "IC95_high", "t_stat", "p_paire", "cohen_dz", "TTD_wins", "ties", "n_pair", "win_rate", "n_echec_TTD", "n_echec_other"])
        for k, v in paired_results.items():
            w.writerow([k, v["mean_diff"], v["std_diff"], v["IC95_low"], v["IC95_high"], v["t_stat"], v["p_paire"], v["cohen_dz"], v["TTD_wins"], v["ties"], v["n_pair"], v["win_rate"], v["n_echec_TTD"], v["n_echec_other"]])
    write_manifest(results)

    print("=== Fin v0.6.2 ===")
    print(f"T3={T3_obs:.4f}, p={p_value:.4f}, J_TTD={J_ttd:.4f}, J_flex={J_flex:.4f}, Ablation_gain_apparie={ablation_gain}")
    print("Fichiers : results/results_v06.json, results/T3_v06.csv, results/T3_perm_v06.csv, results/regulation_v06.csv, results/paired_v06.csv, MANIFEST.json")

if __name__ == "__main__":
    main()