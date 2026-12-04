
================================================================================
DOCUMENT DE PRÉ-ENREGISTREMENT V2.2 — PROTOCOLE TTD (SECTION 20 VERROUILLÉE)
Auteur : Dany Tshiseleka Thoka
Statut : VERSION FINALE À SIGNER ET HORODATER (AVANT EXÉCUTION)
SHA-256 : [À calculer sur le fichier figé après fermeture de la convention LFSR]
================================================================================

SECTION 20 — CONTRÔLES OPÉRATIONNELS VERROUILLÉS (13 RÈGLES)

20.1 — Conditionnement I_1 : indexation et référence de calcul
- Pas k = 0 : début du conditionnement, T_0 = T_a, z_0^{cond} = 0.
- À chaque pas k :
    1) x_k = T_{cible} - T_k
    2) z_{k+1} = z_k + x_k · Δt_{cond}
    3) T_{k+1} = T_k + Δt_{cond} · [a · P_k - k_{th} · (T_k - T_a)]
- État initial de mesure : z_0 = z_{N_{cond}} (évalué après le dernier pas de conditionnement).
- Nombres de référence (tolérance ±0.1) : N_A = 134, z_A = 165.6, N_B = 70, z_0 = 200.2, durée totale = 20.4 s.
- Procédure I_1 en deux phases (seuil z_0 > 200, plafond 60 s, exclusion consignée si non atteint) :
    * Phase A (Chauffe) : P = 60 W jusqu'à T ≥ T_{cible} - 5 °C (x ≤ 5 °C).
    * Phase B (Maintien) : maintien à T_{hold} = T_{cible} - 5 °C (x_{hold} = 5 °C) avec P_{hold} = k_{th} · (T_{hold} - T_a) / a (soit 7.5 W pour T_a = 20 °C, a = 0.02, k_{th} = 0.01).

20.2 — Séquence PRBS
- Bits s_j ∈ {0, 1}, j = 0..19, générés par LFSR 5 bits, polynôme x^5 + x^2 + 1, graine seed_{PRBS} = 20261207, premier bit = 1.
  [Convention LFSR à figer explicitement : sens de décalage, bit de sortie, rétroaction, conversion graine -> état initial, génération des 40 séquences.]
- Niveau : P_{consigne} = 0 W si s_j = 0 ; 100 W si s_j = 1.
- Durée : 10 pas de mesure par niveau (20 niveaux = 200 pas au total).
- Transition : commutation instantanée aux frontières de bloc (sans rampe), suivie de la saturation physique clip.

20.3 — Composition de D_{ident} et validation croisée
- \hat{\mathcal{F}}_2^{TTD} et M_{flex} : entraînés sur D_{ident} = 240 trajectoires factorielles + 40 trajectoires PRBS = 280 trajectoires.
  * Les 240 trajectoires factorielles servent aussi à \mathcal{T}_3 ; les 40 PRBS n'y servent pas.
- \mathcal{F}_1^{TTD}, P, PI, PID : non entraînés sur la PRBS ; définis par équations et gains fixés (K_p = 2.0, K_i = 0.05, K_d = 0.5, K_T = 0.5).
- Validation croisée K = 5 : plis au niveau trajectoire sur les 280 trajectoires, seed_{split} = 20261206, partitions identiques pour TTD et M_{flex}.

20.4 — Traitement et diagnostic de c_0 dans \mathcal{F}_2
- c_0 est estimé librement lors de l'ajustement, avec consignation de T_a du jour dans le CSV.
- Diagnostic obligatoire : comparer \hat{c}_0 à b · (T_{cible} - T_a) théorique.
- Si l'écart dépasse 20 %, signaler un biais de spécification sans modifier c_0 a posteriori.

20.5 — D_{reg} : conditions initiales et perturbations appariées
- Pour chaque trajectoire i = 1..30 : T_{0,i} et z_{0,i} tirés une fois (seed_{reg} = 20261208) et partagés à l'identique entre P, PI, PID, TTD et M_{flex}.
- Perturbation \varepsilon'_t ~ N(0, 0.1^2) générée avec graine dérivée seed_{reg} + i, identique entre les 5 modèles pour une même trajectoire i.

20.6 — Allocation des candidats I_0 / I_1 par jour et par cellule
- 50 candidates générées par cellule et par jour (50 × 8 × 3 = 1200 candidates).
- Sélection des 10 premières admissibles par cellule et par jour dans l'ordre de génération (30 par cellule au total).
- Si moins de 10 admissibles un jour donné pour une cellule : génération d'un lot supplémentaire de 20 candidates ce jour-là pour cette même cellule.

20.7 — Méthode de calibration avant chaque jour
- Mesure avant démarrage de la journée sur thermomètre de référence à T_{ref} = 30 °C et T_{ref} = 40 °C.
- Erreur = moyenne des |T_{capteur} - T_{ref}| sur les deux points.
- Si erreur > 0.5 °C : journée non démarrée, capteur recalibré, événement consigné.

20.8 — Mesure de la dérive ambiante
- Dérive = max_t T_{a,t} - min_t T_{a,t} sur la trajectoire, avec T_{a,t} relevée à chaque pas de mesure.
- Si dérive > 2 °C : trajectoire exclue de l'analyse principale, archivée avec motif "dérive T_a".

20.9 — Conduite en cas de température hors intervalle [15, 60] °C
- En D_{ident} : trajectoire interrompue, z_0 et motif consignés, exclue de l'analyse principale, comptée comme non admissible technique.
- En D_{reg} : trajectoire comptée comme échec de régulation (L_{reg} = +∞ pour le modèle concerné sur cette trajectoire), sans exclusion pour masquer l'échec.

20.10 — Initialisation dérivée PID
- x_{-1} = x_0, d'où un premier terme dérivé nul (x_0 - x_{-1} = 0) sans artifice au pas initial.

20.11 — Séparation innovation \varepsilon'_t vs perturbation ambiante d_t = T_{a,t} - \bar{T}_a
- \varepsilon'_t : bruit du générateur, non observable à t, exclu des prédicteurs principaux (réservé au diagnostic oracle).
- d_t : observable à t, mais également exclu de V2.2 par prudence pour éviter tout biais d'information ; toute inclusion ultérieure fera l'objet d'un nouveau pré-enregistrement.

20.12 — Hypothèses statistiques et diagnostics de permutation (Freedman-Lane)
- Publication systématique : variances par jour et par cellule, test de Levene (diagnostic), graphique QQ des résidus.
- Si Levene p < 0.01 ou ratio de variances > 3 entre cellules : mention explicite "hétérogénéité importante, interprétation prudente" et absence de conclusion ferme.

20.13 — Classification stricte des écarts et violations
- Saturation de commande : P_{consigne} ≠ P_{appliquee} par effet clip -> événement normal ("saturation").
- Dépassement de consigne : P_{consigne} > P_{max} -> événement normal.
- Violation physique : P_{appliquee} > P_{max} + 0.01 W -> anormal, doit valoir 0 ; si > 0, modèle invalide sur la trajectoire.
- Dépassement de température : T_t ∉ [15, 60] °C -> comptabilisé séparément.
================================================================================
