
# Aucune valeur ne doit être en dur ailleurs
T_CIBLE = 40.0
A = 0.02
K_TH = 0.01
DT_MESURE = 1.0
DT_COND = 0.1
Z_REF = 200.0
P_MAX = {0: 100.0, 1: 50.0}  # kappa_code -> Pmax
O_0, O_1 = 20.0, 80.0
P_PRECHAUFFE = 60.0
T_HOLD = 35.0
P_HOLD_NOMINAL = lambda Ta: K_TH*(T_HOLD-Ta)/A
K_P, K_I, K_D, K_T = 2.0, 0.05, 0.5, 0.5
K_P_HOLD = 1.0
LAMBDA_RIDGE = 1.0
BETA = 0.0005
SEEDS = {
  "factoriel": 20261204,
  "perturbations": 20261205,
  "split": 20261206,
  "prbs": 20261207,
  "reg": 20261208,
}
ALPHA = 0.01
B_PERM = 5000
K_CV = 5