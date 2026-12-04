def fit_F2_TTD(X_train, y_train):
    # X = [1, x_t, P_t, kappa, P_t*z_norm], y = x_{t+1}
    # Moindres carrés ordinaires, retourne c0..c4

def fit_flexible(X_train, y_train):
    # v_t = [x, z, kappa, P, x-x_prev, P*z_norm] + [x^2, z^2, x*z]
    # Normalisation : moyenne / écart-type calculés UNIQUEMENT sur train
    # Ridge lambda=1.0, retourne (coef, scaler)
    # Ne jamais normaliser avec test

def predict_F2_TTD(model, x, P, kappa, z_norm): ...
def predict_flexible(model, ...): ...
