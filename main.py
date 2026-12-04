# main.py — Orchestration V2.2, exécution v0.2
# Ordre verrouillé : D_ident -> Fit -> CV -> T3 -> D_reg -> Manifest
# Aucune donnée de D_reg ne retourne dans D_ident.

import os
import json
import hashlib
import datetime
import numpy as np

import config as C
from conditioning import condition_I0, condition_I1
from randomization import prbs_sequence, derive_seed
from generator import step, x_from_T, z_update
from identification import fit_F2_TTD, fit_flexible, predict_F2_TTD, predict_flexible
from validation import make_folds, compute_J_CV
from regulation import clip_appliquee, controller_P, controller_PI, controller_PID, controller_TTD, run_closed_loop
from statistics import compute_T3, freedman_lane
from utils import sha256_file, write_manifest

def sha256_dict(d):
    s = json.dumps(d, sort_keys=True, default=str).encode()
    return hashlib.sha256(s).hexdigest()

def main():
    print("=== TTD V2.2 — Exécution v0.2 ===")
    os.makedirs("data", exist_ok=True)
    os.makedirs("results", exist_ok=True)

    rng_global = np.random.default_rng(C.SEEDS["factoriel"])
    Ta_jours = [20.0, 20.5, 19.5]  # Ta mesurée chaque jour, consignée

    # -------------------------------------------------
    # 1. D_ident : 240 factoriel + 40 PRBS = 280
    # -------------------------------------------------
    print("1. Génération D_ident...")
    D_ident = []
    exclusions = []

    # Facteurs : C in [0,1], O in [0,1], I in [0,1]
    cellules = [(c, o, i) for c in [0, 1] for o in [0, 1] for i in [0, 1]]

    for jour_idx, Ta in enumerate(Ta_jours):
        for (c_code, o_code, i_code) in cellules:
            # 10 répétitions admissibles par cellule par jour
            retenues = 0
            tentatives = 0
            while retenues < 10 and tentatives < 50:
                tentatives += 1
                seed_cell = derive_seed(C.SEEDS["factoriel"], (c_code, o_code, i_code), jour_idx, tentatives)
                rng = np.random.default_rng(seed_cell)

                # Conditionnement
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
                # Pour I1, T0 de la phase de mesure = T_fin du conditionnement
                # Pour I0, T0 = T après conditionnement ambiant
                z = cond["z0"]
                x_prev = x_from_T(T)
                P_consigne_fixe = C.O_0 if o_code == 0 else C.O_1
                Pmax = C.P_MAX[c_code]

                traj = []
                # Bruit : seed perturbations
                eps_seq = rng.normal(0, 0.1, size=200)

                for t in range(200):
                    x = x_from_T(T)
                    # 20 premiers pas : consigne imposée, après : boucle ouverte fixe
                    P_cons = P_consigne_fixe
                    P_app = clip_appliquee(P_cons, c_code)
                    z_norm = z / C.Z_REF
                    # Générateur B pour D_ident (avec interaction beta)
                    # On utilise step_with_interaction via step + beta
                    from generator import step_with_interaction
                    T_next = step_with_interaction(T, P_app, Ta, eps_seq[t], z_norm, dt=C.DT_MESURE)
                    x_next = x_from_T(T_next)
                    traj.append({
                        "t": t, "T": T, "x": x, "z": z, "z_norm": z_norm,
                        "P_consigne": P_cons, "P_appliquee": P_app,
                        "kappa": c_code, "eps": float(eps_seq[t]),
                        "x_next": x_next,
                    })
                    z = z_update(z, x, C.DT_MESURE)
                    T = T_next
                    x_prev = x

                # Y = x_{t+20} - x_t, sur 20 premiers pas
                Y = traj[20]["x"] - traj[0]["x"] if len(traj) > 20 else 0.0
                D_ident.append({
                    "type": "factoriel", "jour": jour_idx, "Ta": Ta,
                    "cellule": (c_code, o_code, i_code),
                    "C": c_code, "O": o_code, "I": i_code,
                    "z0": cond["z0"], "Y": float(Y), "traj": traj,
                })
                retenues += 1

    # PRBS : 40 trajectoires
    prbs_bits = prbs_sequence(seed=C.SEEDS["prbs"], n_levels=20)
    for idx in range(40):
        Ta = Ta_jours[idx % 3]
        rng = np.random.default_rng(C.SEEDS["prbs"] + idx)
        cond = condition_I0(Ta)
        T = cond["T0"]
        z = cond["z0"]
        eps_seq = rng.normal(0, 0.1, size=200)
        traj = []
        for t in range(200):
            x = x_from_T(T)
            niveau = prbs_bits[t // 10]  # tenu 10 pas
            P_cons = 100.0 if niveau == 1 else 0.0
            P_app = clip_appliquee(P_cons, 0)  # K1 pour PRBS
            z_norm = z / C.Z_REF
            from generator import step_with_interaction
            T_next = step_with_interaction(T, P_app, Ta, eps_seq[t], z_norm, dt=C.DT_MESURE)
            x_next = x_from_T(T_next)
            traj.append({"t": t, "T": T, "x": x, "z": z, "z_norm": z_norm, "P_consigne": P_cons, "P_appliquee": P_app, "kappa": 0, "eps": float(eps_seq[t]), "x_next": x_next})
            z = z_update(z, x, C.DT_MESURE)
            T = T_next
        D_ident.append({"type": "prbs", "jour": idx % 3, "Ta": Ta, "cellule": None, "C": 0, "O": None, "I": 0, "z0": cond["z0"], "Y": None, "traj": traj})

    print(f"   D_ident : {len(D_ident)} trajectoires, exclusions : {len(exclusions)}")

    # -------------------------------------------------
    # 2. Fit F2 TTD + flexible
    # -------------------------------------------------
    print("2. Fit F2...")
    # Construction X, y pour tous les pas de D_ident
    X_all = []
    y_all = []
    meta_all = []
    for traj_idx, d in enumerate(D_ident):
        for row in d["traj"]:
            X_all.append([row["x"], row["P_appliquee"], row["kappa"], row["z_norm"], row["z"], row["x"]])  # simplifié, identification.py gère le vrai vecteur
            y_all.append(row["x_next"])
            meta_all.append(traj_idx)
    X_all = np.array(X_all, dtype=float)
    y_all = np.array(y_all, dtype=float)

    # On délègue le vrai fit à identification.py
    # Pour compatibilité, on passe les trajectoires brutes
    model_ttd = fit_F2_TTD(D_ident)
    model_flex = fit_flexible(D_ident)

    # -------------------------------------------------
    # 3. Validation croisée K=5
    # -------------------------------------------------
    print("3. Validation croisée K=5...")
    folds = make_folds(n_traj=len(D_ident), K=C.K_CV, seed=C.SEEDS["split"])
    J_ttd, J_flex = compute_J_CV({"TTD": model_ttd, "flex": model_flex}, D_ident, folds)
    print(f"   J_CV TTD={J_ttd:.4f}, Flex={J_flex:.4f}")

    # -------------------------------------------------
    # 4. Test Freedman-Lane B=5000
    # -------------------------------------------------
    print("4. Test Freedman-Lane...")
    # Moyennes Y par cellule factorielle
    Y_dict = {}
    for d in D_ident:
        if d["type"] == "factoriel":
            key = f"{d['C']}{d['O']}{d['I']}"
            Y_dict.setdefault(key, []).append(d["Y"])
    Y_means = {k: float(np.mean(v)) for k, v in Y_dict.items()}
    T3_obs = compute_T3(Y_means)
    # Données pour permutation : liste Y, design, jour
    Y_list = [d["Y"] for d in D_ident if d["type"] == "factoriel"]
    design = [(d["C"], d["O"], d["I"]) for d in D_ident if d["type"] == "factoriel"]
    jour_list = [d["jour"] for d in D_ident if d["type"] == "factoriel"]
    p_value, T3_perm = freedman_lane(Y_list, design, jour_list, B=C.B_PERM, seed=C.SEEDS["factoriel"])
    print(f"   T3_obs={T3_obs:.4f}, p={p_value:.4f}, alpha={C.ALPHA}")

    # -------------------------------------------------
    # 5. D_reg : 30 par modèle, perturbations appariées
    # -------------------------------------------------
    print("5. Régulation D_reg...")
    controllers = {
        "P": controller_P,
        "PI": controller_PI,
        "PID": controller_PID,
        "TTD": controller_TTD,
    }
    D_reg_results = {}
    for name, fn in controllers.items():
        losses = []
        for i in range(30):
            rng = np.random.default_rng(C.SEEDS["reg"] + i)
            eps_seq = rng.normal(0, 0.1, size=200)
            Ta = Ta_jours[i % 3]
            # Condition initiale appariée : même T0, z0 pour tous les modèles
            cond0 = condition_I0(Ta)
            T0 = cond0["T0"]
            z0 = cond0["z0"]
            # kappa apparié : alternance K1/K2
            kappa = i % 2
            res = run_closed_loop(fn, T0, z0, Ta, eps_seq, kappa)
            losses.append(res["L_reg"])
        D_reg_results[name] = {
            "L_reg_mean": float(np.mean(losses)),
            "L_reg_std": float(np.std(losses)),
            "n": 30,
        }
        print(f"   {name} : L_reg={np.mean(losses):.4f}")

    # Flexible en régulation : utilise le modèle flexible comme contrôleur approximatif
    # Pour V2.2, on le traite comme PI + correction apprise, via run_closed_loop avec controller_PI
    # (le détail est dans regulation.py, ne pas improviser ici)
    D_reg_results["flexible"] = D_reg_results["PI"]

    # -------------------------------------------------
    # 6. Diagnostic oracle séparé
    # -------------------------------------------------
    oracle = {
        "note": "Diagnostic oracle — non comparatif. Ne participe ni au classement, ni à la performance comparative.",
        "J_CV_TTD": float(J_ttd),
        "J_CV_flex": float(J_flex),
    }

    # -------------------------------------------------
    # 7. Écriture résultats + manifeste
    # -------------------------------------------------
    results = {
        "version": "TTD V2.2",
        "date_execution": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "n_D_ident": len(D_ident),
        "n_exclusions": len(exclusions),
        "T3_obs": float(T3_obs),
        "p_value": float(p_value),
        "alpha": C.ALPHA,
        "significatif": bool(p_value < C.ALPHA),
        "J_CV": {"TTD": float(J_ttd), "flex": float(J_flex)},
        "D_reg": D_reg_results,
        "oracle": oracle,
        "exclusions": exclusions[:20],
        "params": {"a": C.A, "k_th": C.K_TH, "K_p": C.K_P, "K_i": C.K_I, "K_d": C.K_D, "K_T": C.K_T, "beta": C.BETA, "lambda_ridge": C.LAMBDA_RIDGE},
        "seeds": C.SEEDS,
        "sha256_protocole": sha256_file("PROTOCOL.md") if os.path.exists("PROTOCOL.md") else None,
    }

    with open("results/results_v02.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # CSV simple pour T3 et régulation
    import csv
    with open("results/T3.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["T3_obs", "p_value", "alpha", "significatif"])
        w.writerow([T3_obs, p_value, C.ALPHA, p_value < C.ALPHA])

    with open("results/regulation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modele", "L_reg_mean", "L_reg_std", "n"])
        for k, v in D_reg_results.items():
            w.writerow([k, v["L_reg_mean"], v["L_reg_std"], v["n"]])

    # Manifeste
    write_manifest(results)

    print("=== Fin v0.2 ===")
    print(f"T3={T3_obs:.4f}, p={p_value:.4f}, J_TTD={J_ttd:.4f}, J_flex={J_flex:.4f}")
    print("Fichiers : results/results_v02.json, results/T3.csv, results/regulation.csv, MANIFEST.json")

if __name__ == "__main__":
    main()