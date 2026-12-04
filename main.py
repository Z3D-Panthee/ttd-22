def main():
    # 1. Conditionnement I0/I1, génération D_ident 240 + PRBS 40
    # 2. Sélection : 50 candidates -> 10 premières admissibles par cellule/jour
    # 3. Fit F2 TTD + flexible, validation K=5
    # 4. Test Freedman-Lane B=5000
    # 5. Génération D_reg 30 par modèle, perturbations appariées seed_reg
    # 6. Calcul L_reg, effort, saturations, violations
    # 7. Diagnostic oracle séparé, tableau "non comparatif"
    # 8. Écriture JSON + CSV + manifeste + SHA-256
