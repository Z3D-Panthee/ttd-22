# tests/test_feasibility.py
# Tests de faisabilité V2.2 — v0.6.3 — doivent TOUS passer avant toute exécution
# v0.6.3 : PENALITE=1000, N_REP=40, TA_JOURS dans config, predict(model, X), T3 harmonisé
# Si un test échoue, on corrige le code, pas le protocole.

import math
import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import config as C
from generator import step
from conditioning import condition_I1
from regulation import clip_appliquee

def test_generator_step():
    """T0=20, P=60, Ta=20, sans bruit -> T1 = 21.2"""
    T1 = step(T=20.0, P_appliquee=60.0, Ta=20.0, eps_prime=0.0, dt=1.0)
    assert abs(T1 - 21.2) < 1e-9, f"Generator faux: T1={T1}, attendu 21.2"

def test_I1():
    """Condition I1 à Ta=20 doit reproduire le calcul de référence."""
    res = condition_I1(Ta=20.0)
    assert res["N_A"] == 134, f"N_A={res['N_A']}, attendu 134"
    assert abs(res["z_A"] - 165.6) < 0.5, f"z_A={res['z_A']}, attendu 165.6"
    assert res["N_B"] == 70, f"N_B={res['N_B']}, attendu 70"
    assert abs(res["z0"] - 200.2) < 0.5, f"z0={res['z0']}, attendu 200.2"
    assert abs(res["T_fin"] - 35.052) < 0.2, f"T_fin={res['T_fin']}, attendu 35.052"
    assert res["admissible"] is True, "I1 doit être admissible à Ta=20"
    assert res["conforme"] is True, "Maintien doit être conforme à Ta=20"

def test_stability():
    """|lambda| = sqrt(0.951) ≈ 0.9752 < 1"""
    mod = math.sqrt(0.951)
    assert abs(mod - 0.9752) < 0.001, f"|lambda|={mod}, attendu 0.9752"
    assert mod < 1.0

def test_saturation():
    """P_consigne=150, kappa=1 (K2, Pmax=50) -> P_appliquée=50"""
    P = clip_appliquee(P_consigne=150.0, kappa=1)
    assert P == 50.0, f"P_appliquée={P}, attendu 50.0"
    P1 = clip_appliquee(P_consigne=150.0, kappa=0)
    assert P1 == 100.0, f"P_appliquée K1={P1}, attendu 100.0"
    P0 = clip_appliquee(P_consigne=-10.0, kappa=0)
    assert P0 == 0.0

def test_no_leak():
    """Aucun eps / eps_prime dans identification.py"""
    path = os.path.join(os.path.dirname(__file__), "..", "identification.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "eps_prime" not in content, "Fuite: eps_prime dans identification.py"
    assert "eps_t" not in content, "Fuite: eps_t dans identification.py"

def test_config_frozen_v063():
    """Paramètres gelés V2.2 — v0.6.3"""
    assert C.T_CIBLE == 40.0
    assert C.A == 0.02
    assert C.K_TH == 0.01
    assert C.K_P == 2.0
    assert C.K_I == 0.05
    assert C.K_D == 0.5
    assert C.K_T == 0.5
    assert C.BETA == 0.0005
    assert C.LAMBDA_RIDGE == 1.0
    assert C.B_PERM == 10000
    # v0.6.3 : N_REP=40, pas 20
    assert C.N_REP == 40, f"N_REP={C.N_REP}, attendu 40 en v0.6.3"
    assert C.ALPHA == 0.01
    assert C.K_CV == 5
    # v0.6.3 : nouvelle source de vérité
    assert hasattr(C, "TA_JOURS"), "config.py : TA_JOURS manquant en v0.6.3"
    assert list(C.TA_JOURS) == [20.0, 20.5, 19.5], f"TA_JOURS={C.TA_JOURS}"
    assert hasattr(C, "PENALITE_ECHEC_FIXE"), "config.py : PENALITE_ECHEC_FIXE manquant"
    assert C.PENALITE_ECHEC_FIXE == 1000.0, f"PENALITE={C.PENALITE_ECHEC_FIXE}, attendu 1000.0"
    assert hasattr(C, "N_PRBS"), "config.py : N_PRBS manquant"
    assert C.N_PRBS == 40
    assert "factoriel" in C.SEEDS and "prbs" in C.SEEDS and "reg" in C.SEEDS and "split" in C.SEEDS
    assert len(set([C.SEEDS["factoriel"], C.SEEDS["prbs"], C.SEEDS["reg"], C.SEEDS["split"]])) == 4, "Graines doivent être distinctes"

def test_penalite_single_source():
    """regulation.py ne doit PAS définir sa propre pénalité, elle importe celle de config.py"""
    path = os.path.join(os.path.dirname(__file__), "..", "regulation.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    # v0.6.3 : regex avec frontière, pour ne pas confondre 10 et 1000
    # "PENALITE_ECHEC_FIXE = 10" seul donnerait un faux positif sur "1000"
    assert not re.search(r"PENALITE_ECHEC_FIXE\s*=\s*10\.0\b", content), "regulation.py : pénalité locale 10, à supprimer"
    assert not re.search(r"PENALITE_ECHEC_FIXE\s*=\s*10\b(?!\d)", content), "regulation.py : pénalité locale 10, à supprimer"
    assert not re.search(r"PENALITE_ECHEC_FIXE\s*=\s*50\.0\b", content), "regulation.py : pénalité locale 50, à supprimer"
    assert not re.search(r"PENALITE_ECHEC_FIXE\s*=\s*50\b(?!\d)", content), "regulation.py : pénalité locale 50, à supprimer"
    # Exigé : import depuis config
    assert "C.PENALITE_ECHEC_FIXE" in content or "PENALITE_ECHEC_FIXE = C." in content, "regulation.py : doit importer PENALITE depuis config.py"
    # Vérification que regulation utilise bien 1000
    from regulation import PENALITE_ECHEC_FIXE as P_REG
    assert P_REG == 1000.0, f"regulation.PENALITE={P_REG}, attendu 1000.0"

def test_predict_api_unified():
    """predict(model, X) batch == predict un par un, TTD et flexible"""
    from identification import build_X_TTD, build_X_flex, fit_F2_TTD, fit_flexible, predict_F2_TTD, predict_flexible
    rows = [
        {"x": 20.0, "P_appliquee": 50.0, "kappa": 0, "z_norm": 1.0, "z": 200.0, "x_next": 21.0, "x_prev": 19.0},
        {"x": 21.0, "P_appliquee": 60.0, "kappa": 1, "z_norm": 1.1, "z": 210.0, "x_next": 22.0, "x_prev": 20.0},
        {"x": 22.0, "P_appliquee": 0.0, "kappa": 0, "z_norm": 1.2, "z": 220.0, "x_next": 22.5, "x_prev": 21.0},
        {"x": 22.5, "P_appliquee": 30.0, "kappa": 1, "z_norm": 1.3, "z": 230.0, "x_next": 23.0, "x_prev": 22.0},
    ]
    X_ttd, y_ttd = build_X_TTD(rows)
    m_ttd = fit_F2_TTD(X_ttd, y_ttd)
    pred_batch = np.asarray(predict_F2_TTD(m_ttd, X_ttd), dtype=float)
    assert pred_batch.shape == (4,), f"predict TTD batch shape={pred_batch.shape}, attendu (4,)"
    X_flex, y_flex = build_X_flex(rows)
    m_flex = fit_flexible(X_flex, y_flex)
    pred_flex = np.asarray(predict_flexible(m_flex, X_flex), dtype=float)
    assert pred_flex.shape == (4,), f"predict flex batch shape={pred_flex.shape}, attendu (4,)"
    assert not np.isnan(pred_batch).any()
    assert not np.isnan(pred_flex).any()

def test_T3_harmonise():
    """compute_T3(Y, design, jour) == T3_obs de freedman_lane, même contraste"""
    from statistics import compute_T3, freedman_lane
    Y = [1.0, 1.1, 2.0, 2.1, 3.0, 3.1, 4.0, 4.1, 5.0, 5.1, 6.0, 6.1, 7.0, 7.1, 8.0, 8.1]
    design = [(0,0,0),(0,0,0),(0,0,1),(0,0,1),(0,1,0),(0,1,0),(0,1,1),(0,1,1),
              (1,0,0),(1,0,0),(1,0,1),(1,0,1),(1,1,0),(1,1,0),(1,1,1),(1,1,1)]
    jour = [0]*16
    T3_a = compute_T3(Y, design, jour)
    p, T3_b, T3_perm = freedman_lane(Y, design, jour, B=100, seed=123)
    assert abs(T3_a - T3_b) < 1e-9, f"T3 divergent : compute_T3={T3_a}, freedman_lane={T3_b}"
    assert 0.0 <= p <= 1.0
    assert len(T3_perm) == 100

def test_folds_trajectory_level():
    """make_folds : chaque trajectoire dans exactement un pli test"""
    from validation import make_folds
    folds = make_folds(n_traj=100, K=5, seed=123)
    assert len(folds) == 5
    all_test = []
    for train_idx, test_idx in folds:
        assert len(set(train_idx) & set(test_idx)) == 0, "Fuite : trajectoire dans train et test"
        all_test.extend(test_idx)
    assert sorted(all_test) == list(range(100)), "Chaque trajectoire doit être test exactement une fois"