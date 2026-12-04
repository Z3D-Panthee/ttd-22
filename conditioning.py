def condition_I0(Ta):
    # Delta = |T_cible - Ta|
    # T_cond = 2.0 si Delta==0 sinon min(2.0, 45/Delta), plancher 0.5
    # N_cond = round(T_cond / 0.1)
    # Boucle k=0..N-1 : x_k, z_{k+1}=z_k+x_k*0.1, T_{k+1} avec P=0, dt=0.1
    # Retourne (z0, T0, admissible = |z0|<50)

def condition_I1(Ta):
    # Phase A : P=60 jusqu'à T >= 35.0, dt=0.1, intégration z
    # Phase B : P = P_hold = kth*(35-Ta)/a, constant, jusqu'à z>200 ou 60s total
    # Retourne (z0, T_fin, admissible = z0>200, conforme = |T_fin-35|<=2)
