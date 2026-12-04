# config.py — TTD V2.2 / v0.3
# Changements v0.3 : B_PERM 5000 -> 10000, N_REP 10 -> 20

import numpy as np

# -------------------------------------------------
# Paramètres physiques / modèle
# -------------------------------------------------
A = 1.0
K_TH = 0.1
K_P = 1.0
K_I = 0.1
K_D = 0.05
K_T = 0.5
BETA = 0.1
LAMBDA_RIDGE = 1.0

Z_REF = 1000.0
DT_MESURE = 0.1

# Consignes O
O_0 = 0.0
O_1 = 100.0

# -------------------------------------------------
# Protocole v0.3
# -------------------------------------------------
K_CV = 5
ALPHA = 0.01

# v0.3 : plus de puissance
B_PERM = 10000  # v0.2 = 5000
N_REP = 20      # v0.2 = 10, nombre de répétitions par cellule par jour

N_PRBS = 40
N_REG = 30

# -------------------------------------------------
# Seeds — verrouillés, ne pas changer entre v0.2 et v0.3
# sauf si tu veux une réplication indépendante
# -------------------------------------------------
SEEDS = {
    "factoriel": 42,
    "prbs": 123,
    "split": 7,
    "reg": 999,
}