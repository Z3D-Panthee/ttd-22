# config.py — TTD V2.2 / v0.6 EUREKA
# v0.6 : N_REP 20 -> 40, graine indépendante, règles préenregistrées
# Base : config.py v0.5, modifications listées ci-dessous
# CORRECTIONS v0.6 (audit) :
# - TTD = PI + interaction, PAS PID + interaction
# - z = accumulation erreur thermique, PAS "usure physique"
# - kappa = état de configuration, PAS une propriété physique
# - ALPHA = 0.01 fixé AVANT, ne pas changer après

T_CIBLE = 40.0
A = 0.02
K_TH = 0.01
DT_MESURE = 1.0
DT_COND = 0.1
Z_REF = 200.0
P_MAX = {0: 100.0, 1: 50.0}
O_0, O_1 = 20.0, 80.0
P_PRECHAUFFE = 60.0
T_HOLD = 35.0
P_HOLD_NOMINAL = lambda Ta: K_TH*(T_HOLD-Ta)/A
K_P, K_I, K_D, K_T = 2.0, 0.05, 0.5, 0.5
K_P_HOLD = 1.0
LAMBDA_RIDGE = 1.0
BETA = 0.0005
SEEDS = {
  "factoriel": 20261211,  # v0.6 INDEPENDANT, v0.5 = 20261210
  "perturbations": 20261205,  # inchangé v0.5
  "split": 20261206,  # inchangé v0.5
  "prbs": 20261207,  # inchangé v0.5
  "reg": 20261208,  # inchangé v0.5
}
ALPHA = 0.01  # inchangé, fixé AVANT
B_PERM = 10000  # inchangé
K_CV = 5  # inchangé
N_REP = 40  # v0.6, v0.5 = 20
N_PRBS = 40  # inchangé
N_REG = 30  # inchangé

# --- Règles préenregistrées v0.6 ---
# Effectif attendu : 8 cellules x N_REP x 3 jours + 40 PRBS = 1000
# Si N != 1000, main.py doit S'ARRÊTER avec RuntimeError, pas warning

# Règle échecs (Correction 7) :
# Échec = L_reg = inf (T hors [15, 60])
# On publie TOUJOURS les deux chiffres :
#  - L_reg_mean_succes : moyenne sur réussies uniquement
#  - L_reg_mean_penalise : moyenne où échec = pire L_reg observé + ECHEC_PENALITE
# Classement principal = L_reg_mean_penalise, pour ne pas récompenser l'échec.
ECHEC_PENALITE = 10.0

# Règle flexible (Correction 5) :
# Le modèle flexible prédictif n'est PAS un contrôleur.
# On NE copie PAS PI sous le nom flexible.
# En régulation, on compare uniquement : P, PI, PID, TTD, TTD_ablated.
# Le flexible n'apparaît qu'en prédiction (J_CV), jamais en régulation.

# Règle ablation (Correction 8) :
# L'ablation se juge sur différences APPARIÉES (même eps, même Ta, même kappa),
# pas sur différence de deux moyennes. On publie mean_diff, std_diff, IC, win_rate.

# Règle 12 cellules (Correction 4) :
# D_ident : 12 cellules = 2 kappa x 3 Ta x 2 I
# D_reg v0.6 : on ne prétend PAS tester 12 cellules en régulation si on n'utilise que I0.
# On teste explicitement kappa x Ta (I=0) en régulation, et on l'écrit comme tel.