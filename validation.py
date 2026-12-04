def make_folds(n_traj, K=5, seed=20261206):
    # Plis au niveau trajectoire, mêmes plis pour TTD et flexible
    # Retourne liste de (train_idx, test_idx)

def compute_J_CV(models, folds):
    # J_CV = MSE sur prédictions hors échantillon
    # Secondaires : MAE, biais, MSE par cellule, MSE par jour
