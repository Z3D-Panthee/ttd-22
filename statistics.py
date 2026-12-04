def compute_T3(Y_dict):
    # Y_dict : moyennes par cellule 000..111
    # T3 = Y111-Y110-Y101-Y011+Y100+Y010+Y001-Y000

def freedman_lane(Y, design, jour, B=5000, seed=20261204):
    # 1. Ajuste M0 (sans COI)
    # 2. Résidus, permutation intra-jour
    # 3. Y^(b) = Y_hat_M0 + e^(b)
    # 4. Ajuste M1, calcule T3^(b)
    # 5. p = (1 + #{|T3^(b)|>=|T3_obs|}) / 5001
    # Retourne (T3_obs, p, diagnostics)
