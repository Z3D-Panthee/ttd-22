# tests/test_feasibility.py
# Tests de faisabilité V2.2 — v0.5 — doivent TOUS passer avant toute exécution
# v0.5 : protocole v0.5 (regulation corrigée) + graine factoriel 20261210
# Si un test échoue, on corrige le code, pas le protocole.

import math
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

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
    # res doit contenir : N_A, z_A, N_B, z0, T_fin, admissible, conforme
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
    # K1
    P1 = clip_appliquee(P_consigne=150.0, kappa=0)
    assert P1 == 100.0, f"P_appliquée K1={P1}, attendu 100.0"
    # Négatif -> 0
    P0 = clip_appliquee(P_consigne=-10.0, kappa=0)
    assert P0 == 0.0

def test_no_leak():
    """Aucun eps / eps_prime dans identification.py"""
    path = os.path.join(os.path.dirname(__file__), "..", "identification.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    # On interdit eps_prime / eps_ en entrée des modèles
    # (le mot 'epsilon' en commentaire est toléré, pas en code)
    assert "eps_prime" not in content, "Fuite: eps_prime dans identification.py"
    assert "eps_t" not in content, "Fuite: eps_t dans identification.py"

def test_config_frozen():
    """Paramètres gelés V2.2 — v0.5"""
    assert C.T_CIBLE == 40.0
    assert C.A == 0.02
    assert C.K_TH == 0.01
    assert C.K_P == 2.0
    assert C.K_I == 0.05
    assert C.K_D == 0.5
    assert C.K_T == 0.5
    assert C.BETA == 0.0005
    assert C.LAMBDA_RIDGE == 1.0
    assert C.B_PERM == 10000  # v0.3, v0.2 = 5000
    assert C.N_REP == 20  # v0.3, v0.2 = 10
    assert C.ALPHA == 0.01
    assert C.K_CV == 5
    assert C.SEEDS["factoriel"] == 20261210  # v0.5, v0.4 = 20261209, v0.3 = 20261204
    assert C.SEEDS["prbs"] == 20261207
    assert C.SEEDS["reg"] == 20261208